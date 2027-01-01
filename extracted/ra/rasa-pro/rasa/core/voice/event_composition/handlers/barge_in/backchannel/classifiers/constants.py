"""Values shared by the backchannel classifiers.

A classifier keeps its own model URL, prompt, and threshold.
"""

# ---------------------------------------------------------------------------
# ONNX
# ---------------------------------------------------------------------------

# The ONNX export is built for this input length.
MAX_TOKENS = 256

# One thread per inference keeps concurrent calls from oversubscribing the
# CPU shared with the event loop.
ONNX_INTRA_OP_NUM_THREADS = 1
ONNX_INTER_OP_NUM_THREADS = 1

# Names of the tensors the ONNX session expects.
INPUT_IDS = "input_ids"
ATTENTION_MASK = "attention_mask"
TOKEN_TYPE_IDS = "token_type_ids"

# ---------------------------------------------------------------------------
# Hugging Face
# ---------------------------------------------------------------------------

# Files and keys in the Transformers checkout next to the model.
TOKENIZER_FILE_NAME = "tokenizer.json"
CONFIG_FILE_NAME = "config.json"
ID2LABEL_KEY = "id2label"
ARCHITECTURES_KEY = "architectures"

# ---------------------------------------------------------------------------
# NLI
# ---------------------------------------------------------------------------

# Logit index of the entailment label for each Transformers architecture we
# load. The models do not share an index, and the label is not looked up by
# name in config.json.
NLI_ENTAILMENT_INDEX_BY_MODEL_CLASS = {
    "DebertaV2ForSequenceClassification": 0,
    "ModernBertForSequenceClassification": 1,
}

# ---------------------------------------------------------------------------
# Other
# ---------------------------------------------------------------------------

# Per-read socket timeout while a model file downloads. A stalled host then
# fails the load instead of holding startup open.
DOWNLOAD_TIMEOUT_SECONDS = 60

# Scoring budget shared by every backchannel classifier.
TIMEOUT_SECONDS = 0.2
