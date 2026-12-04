class BusinessGenerationUnavailable(RuntimeError):
    """A stable parent received work while its Generation was unavailable."""

    def __init__(self, node_id: str, status: str):
        self.node_id = node_id
        self.status = status
        super().__init__(
            f"业务 Generation 暂不可用: node_id={node_id} status={status}"
        )
