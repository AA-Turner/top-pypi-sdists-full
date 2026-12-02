"""S3StorageClient の認証経路の契約テスト (3.2.3。鍵なし = EKS の IRSA など)。

固定する契約:
  1. aws_access_key_id と aws_secret_access_key の両方があればその鍵を使う (従来どおり)
  2. 両方とも無ければ鍵を渡さず、boto3 の既定の探し方に任せる
     (EKS の IRSA = AWS_ROLE_ARN + AWS_WEB_IDENTITY_TOKEN_FILE、環境変数 など)
  3. 片方だけなら構築時に StorageConfigError (既定の探し方へ黙って倒さない)
  4. 空文字 / 空白だけの鍵は「無し」(設定ファイルで空にした形)
  5. str(config) / repr(config) に鍵が出ない
  6. 後方互換: 位置引数 S3Config("bucket", "key", "secret") と from_dict の従来の形

AWS には繋がない: 本物の boto3 で client を作り、署名に使う資格情報の出どころ
(botocore の Credentials.method) を見る。IRSA の資格情報は使うまで STS を呼ばない。
~/.aws の設定やこのマシンの環境変数に左右されないよう、AWS_* を消して設定ファイルを
存在しない場所へ向ける。

実行: python -m pytest tests/storage/test_s3_credential.py -v
"""

from __future__ import annotations

import pytest

boto3 = pytest.importorskip("boto3")

from agenticstar_platform.storage import S3Config, StorageConfigError  # noqa: E402
from agenticstar_platform.storage.s3 import S3StorageClient  # noqa: E402


@pytest.fixture(autouse=True)
def _isolated_aws_env(monkeypatch, tmp_path):
    """このマシンの AWS の設定を読ませない"""
    import os

    for name in list(os.environ):
        if name.startswith("AWS_"):
            monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("AWS_CONFIG_FILE", str(tmp_path / "no-config"))
    monkeypatch.setenv("AWS_SHARED_CREDENTIALS_FILE", str(tmp_path / "no-credentials"))
    monkeypatch.setenv("AWS_EC2_METADATA_DISABLED", "true")


def _credentials(client: S3StorageClient):
    return client._s3_client._request_signer._credentials


def test_access_keys_are_used_when_both_are_given():
    client = S3StorageClient(S3Config(
        bucket_name="bucket",
        aws_access_key_id="AKIAEXAMPLEKEY",
        aws_secret_access_key="example-secret",
        region_name="ap-northeast-1",
    ))
    creds = _credentials(client)
    assert creds.method == "explicit"
    assert creds.access_key == "AKIAEXAMPLEKEY"
    assert client._s3_client.meta.region_name == "ap-northeast-1"


def test_irsa_is_used_when_no_keys_are_given(monkeypatch, tmp_path):
    token_file = tmp_path / "token"
    token_file.write_text("eyJhbGciOiJSUzI1NiJ9.e30.sig")
    monkeypatch.setenv("AWS_ROLE_ARN", "arn:aws:iam::123456789012:role/runner")
    monkeypatch.setenv("AWS_WEB_IDENTITY_TOKEN_FILE", str(token_file))

    client = S3StorageClient(S3Config(bucket_name="bucket", region_name="us-east-1"))

    assert _credentials(client).method == "assume-role-with-web-identity"
    assert client._s3_client.meta.region_name == "us-east-1"


def test_environment_keys_are_found_when_no_keys_are_given(monkeypatch):
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "AKIAFROMENV")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "secret-from-env")

    client = S3StorageClient(S3Config.from_dict({"bucket_name": "bucket"}))

    creds = _credentials(client)
    assert creds.method == "env"
    assert creds.access_key == "AKIAFROMENV"


@pytest.mark.parametrize(
    "key_id, secret",
    [("AKIAEXAMPLEKEY", None), (None, "example-secret"), ("AKIAEXAMPLEKEY", ""), ("  ", "example-secret")],
)
def test_only_one_key_is_a_config_error(key_id, secret, monkeypatch):
    # 既定の探し方で取れる資格情報があっても、黙ってそちらへ倒さない
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "AKIAFROMENV")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "secret-from-env")
    with pytest.raises(StorageConfigError, match="both aws_access_key_id and aws_secret_access_key, or neither"):
        S3StorageClient(S3Config(bucket_name="bucket", aws_access_key_id=key_id, aws_secret_access_key=secret))


def test_blank_keys_mean_no_keys(monkeypatch):
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "AKIAFROMENV")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "secret-from-env")
    config = S3Config.from_dict({"bucket_name": "bucket", "aws_access_key_id": "", "aws_secret_access_key": "   "})

    assert config.aws_access_key_id is None
    assert config.aws_secret_access_key is None
    assert config.uses_access_keys is False
    assert _credentials(S3StorageClient(config)).method == "env"


@pytest.mark.parametrize("blank", ["", "   "])
def test_blank_secret_str_keys_mean_no_keys(blank, monkeypatch):
    pydantic = pytest.importorskip("pydantic")
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "AKIAFROMENV")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "secret-from-env")
    config = S3Config(
        bucket_name="bucket",
        aws_access_key_id=pydantic.SecretStr(blank),
        aws_secret_access_key=pydantic.SecretStr(blank),
    )
    assert config.uses_access_keys is False
    assert _credentials(S3StorageClient(config)).method == "env"


def test_partly_blank_secret_str_keys_are_a_config_error():
    pydantic = pytest.importorskip("pydantic")
    with pytest.raises(StorageConfigError, match="or neither"):
        S3StorageClient(S3Config(
            bucket_name="bucket",
            aws_access_key_id=pydantic.SecretStr("AKIAEXAMPLEKEY"),
            aws_secret_access_key=pydantic.SecretStr(""),
        ))


def test_nonblank_keys_are_kept_exactly():
    """空でない鍵は前後の空白も含めてそのまま署名に使う（S3 互換のストレージの鍵を変えない）"""
    client = S3StorageClient(S3Config(
        bucket_name="bucket",
        aws_access_key_id=" AKIAEXAMPLEKEY ",
        aws_secret_access_key=" significant secret ",
    ))
    creds = _credentials(client)
    assert creds.access_key == " AKIAEXAMPLEKEY "
    assert creds.secret_key == " significant secret "


def test_secret_str_keys_are_kept_and_used():
    pydantic = pytest.importorskip("pydantic")
    config = S3Config(
        bucket_name="bucket",
        aws_access_key_id=pydantic.SecretStr("AKIAEXAMPLEKEY"),
        aws_secret_access_key=pydantic.SecretStr("example-secret"),
    )
    assert config.uses_access_keys is True
    assert _credentials(S3StorageClient(config)).access_key == "AKIAEXAMPLEKEY"


def test_str_and_repr_do_not_show_keys():
    config = S3Config(bucket_name="bucket", aws_access_key_id="AKIAEXAMPLEKEY", aws_secret_access_key="example-secret")
    for text in (str(config), repr(config)):
        assert "AKIAEXAMPLEKEY" not in text
        assert "example-secret" not in text
    assert "credentials=***" in str(config)
    assert "credentials=default" in str(S3Config(bucket_name="bucket"))


def test_backward_compatible_construction():
    positional = S3Config("bucket", "AKIAEXAMPLEKEY", "example-secret", "eu-west-1")
    assert positional.aws_access_key_id == "AKIAEXAMPLEKEY"
    assert positional.aws_secret_access_key == "example-secret"
    assert positional.region_name == "eu-west-1"

    from_dict = S3Config.from_dict({
        "bucket_name": "bucket",
        "aws_access_key_id": "AKIAEXAMPLEKEY",
        "aws_secret_access_key": "example-secret",
        "region_name": "ap-northeast-1",
        "endpoint_url": "http://minio:9000",
    })
    assert from_dict.uses_access_keys is True
    assert from_dict.endpoint_url == "http://minio:9000"
    client = S3StorageClient(from_dict)
    assert client._s3_client.meta.endpoint_url == "http://minio:9000"
