from unittest.mock import Mock

from tools.registry import TOOL_REGISTRY, execute_tool


def test_execute_registered_tool(monkeypatch):
    """Execute an approved function."""

    tool = Mock(
        return_value={
            "success": True,
            "data": {"temperature_celsius": 10},
        }
    )

    monkeypatch.setitem(
        TOOL_REGISTRY,
        "get_current_weather",
        tool,
    )

    result = execute_tool(
        "get_current_weather",
        {"city": "Dublin"},
    )

    assert result["success"] is True

    tool.assert_called_once_with(city="Dublin")


def test_unknown_tool():
    """Reject functions outside the registry."""

    result = execute_tool(
        "delete_database",
        {},
    )

    assert result["success"] is False
    assert result["error"] == "UNKNOWN_TOOL"


def test_missing_arguments():
    """Reject missing required arguments."""

    result = execute_tool(
        "get_current_weather",
        {},
    )

    assert result["success"] is False
    assert result["error"] == "INVALID_ARGUMENTS"


def test_unexpected_arguments():
    """Reject arguments outside the function signature."""

    result = execute_tool(
        "get_current_weather",
        {
            "city": "Dublin",
            "unknown": True,
        },
    )

    assert result["error"] == "INVALID_ARGUMENTS"


def test_invalid_argument_object():
    """Reject arguments that are not dictionaries."""

    result = execute_tool(
        "get_current_weather",
        "Dublin",
    )

    assert result["error"] == "INVALID_ARGUMENTS"


def test_tool_execution_failure(monkeypatch):
    """Convert unexpected exceptions into structured errors."""

    def failing_tool():
        raise RuntimeError("Unexpected failure")

    monkeypatch.setitem(
        TOOL_REGISTRY,
        "failing_tool",
        failing_tool,
    )

    result = execute_tool(
        "failing_tool",
        {},
    )

    assert result["success"] is False
    assert result["error"] == "TOOL_EXECUTION_FAILED"
