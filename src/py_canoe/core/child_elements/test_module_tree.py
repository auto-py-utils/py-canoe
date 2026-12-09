from dataclasses import dataclass, field
from enum import Enum


class TestTreeNodeKind(Enum):
    """Kind of a node in the hierarchy of a test environment."""

    __test__ = False

    FOLDER = "folder"
    MODULE = "module"
    GROUP = "group"
    CASE = "case"
    UNDEFINED = "undefined"


@dataclass(frozen=True, slots=True)
class TestTreeNode:
    """A node in the hierarchy of CANoe test folders, test modules, test groups and test cases.

    Attributes:
        kind: What the node represents (folder, module, group, case or undefined).
        name: Name of the folder, module, group or test case.
        enabled: Whether the node is activated in CANoe.
        ident: Test case ID (only set for test cases, empty otherwise).
        children: Nested nodes in CANoe order. Empty for test cases.
    """

    __test__ = False

    kind: TestTreeNodeKind
    name: str
    enabled: bool
    ident: str = ""
    children: tuple["TestTreeNode", ...] = field(default=())
