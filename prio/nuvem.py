"""Ponte entre AWS S3 e OCI Object Storage. As duas falam a interface S3, então um cliente só atende as duas.

Endereços: s3://balde/chave e oci://balde/chave.
Variáveis de ambiente
  AWS   credenciais padrão do boto3 (papel da máquina, perfil ou variáveis AWS_*); AWS_S3_ENDPOINT só para emulador
  OCI   OCI_NAMESPACE, OCI_REGIAO, OCI_CHAVE, OCI_SEGREDO (Customer Secret Key); OCI_ENDPOINT só para emulador
"""
import hashlib, json, os, re
import boto3
from botocore.config import Config
from botocore.exceptions import ClientError

LIMITE = 20 * 1024 * 1024
# A OCI não aceita os somadores novos que o boto3 passou a mandar por padrão; "when_required" desliga isso.
_CFG = dict(retries=dict(max_attempts=5, mode="adaptive"), connect_timeout=5, read_timeout=30,
            request_checksum_calculation="when_required", response_checksum_validation="when_required")


class ErroNuvem(Exception):
    pass


def cliente(esquema):
    if esquema == "s3":
        return boto3.client("s3", endpoint_url=os.environ.get("AWS_S3_ENDPOINT") or None, config=Config(**_CFG))
    if esquema == "oci":
        e = os.environ.get("OCI_ENDPOINT")
        if not e:
            try:
                e = f"https://{os.environ['OCI_NAMESPACE']}.compat.objectstorage.{os.environ['OCI_REGIAO']}.oraclecloud.com"
            except KeyError as f:
                raise ErroNuvem(f"falta a variável {f.args[0]}") from None
        return boto3.client("s3", endpoint_url=e, region_name=os.environ.get("OCI_REGIAO", "sa-saopaulo-1"),
                            aws_access_key_id=os.environ.get("OCI_CHAVE"), aws_secret_access_key=os.environ.get("OCI_SEGREDO"),
                            config=Config(s3=dict(addressing_style="path"), signature_version="s3v4", **_CFG))
    raise ErroNuvem(f"esquema desconhecido: {esquema}")


def separar(endereco):
    m = re.fullmatch(r"(s3|oci)://([a-zA-Z0-9][a-zA-Z0-9._-]{1,61}[a-zA-Z0-9])/([^\s]{1,900})", endereco)
    if not m or ".." in m[3].split("/"):
        raise ErroNuvem("endereço inválido: use s3://balde/chave ou oci://balde/chave")
    permitidos = [b for b in os.environ.get("PRIO_BALDES", "").split(",") if b]
    if f"{m[1]}://{m[2]}" not in permitidos:
        raise ErroNuvem(f"balde fora da lista PRIO_BALDES: {m[1]}://{m[2]}")
    return m[1], m[2], m[3]


def ler(endereco):
    e, b, k = separar(endereco)
    try:
        r = cliente(e).get_object(Bucket=b, Key=k)
        if r["ContentLength"] > LIMITE:
            raise ErroNuvem("arquivo maior que 20 MB")
        dado = r["Body"].read()
    except ClientError as x:
        raise ErroNuvem(f"{endereco}: {x.response['Error'].get('Code')}") from None
    sha = r.get("Metadata", {}).get("sha256")
    if sha and sha != hashlib.sha256(dado).hexdigest():
        raise ErroNuvem(f"{endereco}: conteúdo não bate com o SHA-256 gravado")
    return dado


def gravar(endereco, dado, tipo="application/json"):
    e, b, k = separar(endereco)
    sha = hashlib.sha256(dado).hexdigest()
    try:
        cliente(e).put_object(Bucket=b, Key=k, Body=dado, ContentType=tipo, Metadata={"sha256": sha})
    except ClientError as x:
        raise ErroNuvem(f"{endereco}: {x.response['Error'].get('Code')}") from None
    return sha


def copiar(origem, destino):
    """Leva um objeto de uma nuvem à outra. Se o destino já tem o mesmo conteúdo, não grava de novo."""
    dado = ler(origem)
    sha = hashlib.sha256(dado).hexdigest()
    e, b, k = separar(destino)
    try:
        if cliente(e).head_object(Bucket=b, Key=k).get("Metadata", {}).get("sha256") == sha:
            return dict(origem=origem, destino=destino, sha256=sha, bytes=len(dado), gravou=False)
    except ClientError as x:
        if x.response["Error"].get("Code") not in ("404", "NoSuchKey", "NotFound"):
            raise ErroNuvem(f"{destino}: {x.response['Error'].get('Code')}") from None
    gravar(destino, dado)
    if hashlib.sha256(ler(destino)).hexdigest() != sha:
        raise ErroNuvem(f"{destino}: cópia não confere")
    return dict(origem=origem, destino=destino, sha256=sha, bytes=len(dado), gravou=True)


if __name__ == "__main__":
    import sys
    print(json.dumps(copiar(sys.argv[1], sys.argv[2]), indent=1))
