"""Error raised when mas-studio flow cannot use a connect address."""


class AgentTargetError(ValueError):
    """Raised when a studio connect address is missing or not local."""
