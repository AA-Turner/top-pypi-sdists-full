cd src

set -o errexit
set -o verbose

# Most hosts come with uv preinstalled. When one doesn't, install it into the working
# directory; later functions add this directory to PATH.
UV_BIN_DIR="$PWD/uv-bin"
if ! command -v uv >/dev/null 2>&1; then
  if [ "Windows_NT" = "$OS" ]; then
    UV_INSTALL_DIR=$(cygpath -w "$UV_BIN_DIR") UV_NO_MODIFY_PATH=1 \
      powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
  else
    curl -LsSf https://astral.sh/uv/install.sh | UV_INSTALL_DIR="$UV_BIN_DIR" UV_NO_MODIFY_PATH=1 sh
  fi
  export PATH="$UV_BIN_DIR:$PATH"
fi
uv --version

# uv uses a matching Python already on the host, or downloads one.
uv sync --locked --python "$PYTHON_VERSION"
