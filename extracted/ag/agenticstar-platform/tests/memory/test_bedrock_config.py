"""記憶のモデルを Bedrock にしたとき、変換の結果を mem0 が受け取れること。"""
import pytest

from agenticstar_platform.memory.semantic import LLMProviderConfig, convert_embedder_to_mem0, convert_llm_to_mem0


class _Secret:
    def get_secret_value(self):
        return "s"


@pytest.mark.parametrize("secret", ["s", _Secret()])
def test_mem0_accepts_the_bedrock_config(secret):
    bedrock = pytest.importorskip("mem0.configs.llms.aws_bedrock")
    embeddings = pytest.importorskip("mem0.configs.embeddings.base")
    config = LLMProviderConfig(model="bedrock/m", api_key="", aws_access_key_id="a", aws_region_name="ap-northeast-1")
    config.aws_secret_access_key = secret
    for built in (bedrock.AWSBedrockConfig(**convert_llm_to_mem0(config)["config"]),
                  embeddings.BaseEmbedderConfig(**convert_embedder_to_mem0(config)["config"])):
        assert built.aws_region == "ap-northeast-1"
        assert built.aws_secret_access_key == "s"
