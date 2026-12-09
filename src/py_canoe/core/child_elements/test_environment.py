from py_canoe.core.child_elements.test_module import TestModule
from py_canoe.core.child_elements.test_module_tree import TestTreeNode, TestTreeNodeKind
from py_canoe.core.child_elements.test_modules import TestModules
from py_canoe.core.child_elements.test_report import TestReport
from py_canoe.core.child_elements.test_setup_folder_ext import TestSetupFolderExt
from py_canoe.core.child_elements.test_setup_folders import TestSetupFolders
from py_canoe.core.child_elements.test_setup_items import TestSetupItems
from py_canoe.core.com_session import dispatch_com_object


class TestEnvironment:
    """The TestEnvironment object represents a test environment in the test setup.

    Properties:
        enabled: Activates/deactivates the test environment.
        folders: Returns a TestSetupFolders collection.
        full_name: Returns the complete path to the test environment.
        items: Returns a TestSetupItems collection (deprecated).
        modified: Indicates whether the test environment has been changed since the last load/save.
        name: Returns the name of the test environment.
        path: Returns the path to the test environment.
        report: Returns a TestReport object.
        test_modules: Returns a TestModules collection.

    Methods:
        execute_all: Executes all test modules in the test environment (deprecated).
        save: Saves the test environment.
        save_as: Saves the test environment in older formats.
        stop_sequence: Stops the test sequence (deprecated).
        get_all_test_modules: Recursively fetches all test modules from all folders and items.
        get_test_module_tree: Returns folders and test modules as a hierarchy.
    """

    __test__ = False

    def __init__(self, com_object):
        self.com_object = dispatch_com_object(com_object)

    @property
    def enabled(self) -> bool:
        """Activates/deactivates a test environment or returns whether the test environment
        is in an active/inactive state. Default value is False."""
        return self.com_object.Enabled

    @enabled.setter
    def enabled(self, value: bool) -> None:
        self.com_object.Enabled = value

    @property
    def folders(self) -> TestSetupFolders:
        """Returns a TestSetupFolders collection."""
        return TestSetupFolders(self.com_object.Folders)

    @property
    def full_name(self) -> str:
        """Returns the complete path to the test environment."""
        return self.com_object.FullName

    @property
    def items(self) -> TestSetupItems:
        """Returns a TestSetupItems collection (deprecated).

        Use folders and test_modules instead.
        """
        return TestSetupItems(self.com_object.Items)

    @property
    def modified(self) -> bool:
        """Indicates whether the test environment has been changed since the last time
        it has been loaded/saved."""
        return self.com_object.Modified

    @property
    def name(self) -> str:
        """Returns the name of the test environment."""
        return self.com_object.Name

    @property
    def path(self) -> str:
        """Returns the path to the test environment."""
        return self.com_object.Path

    @property
    def report(self) -> TestReport:
        """Returns a TestReport object for this test environment.

        The wrapper (and its COM event sink) is cached after first access.
        """
        if getattr(self, "_report", None) is None:
            self._report = TestReport(self.com_object.Report)
        return self._report

    @property
    def test_modules(self) -> TestModules:
        """Returns a TestModules collection."""
        return TestModules(self.com_object.TestModules)

    def execute_all(self) -> None:
        """Executes all test modules in the test environment.

        .. deprecated::
            Use TestModule.Start and the corresponding event handlers instead.
        """
        self.com_object.ExecuteAll()

    def save(self, name: str | None = None, prompt_user: bool = False) -> None:
        """Saves the test environment.

        Args:
            name: Sets the (new) path for the test environment, if applicable.
                  If no path is specified, the test environment is saved under its current name.
                  If it is not saved yet, the user will be prompted for a name.
            prompt_user: Indicates whether the user should intervene in error situations.
                         Default is False.
        """
        if name is None:
            self.com_object.Save()
        else:
            self.com_object.Save(name, prompt_user)

    def save_as(self, name: str, major: int, minor: int, prompt_user: bool = False) -> None:
        """Saves the test environment in older formats.

        Args:
            name: The path of the file in which the test environment will be saved.
            major: Prefix of the version number (e.g. 5 for version 5.1).
            minor: Suffix of the version number (e.g. 1 for version 5.1).
                   Use 0, 0 to save in the current application version format.
            prompt_user: Indicates whether the user should intervene in error situations.
                         Default is False.
        """
        self.com_object.SaveAs(name, major, minor, prompt_user)

    def stop_sequence(self) -> None:
        """Stops the test sequence.

        .. deprecated::
            Use TestModule.Stop instead.
        """
        self.com_object.StopSequence()

    def get_all_test_modules(self) -> dict:
        """Recursively fetches all test modules from this test environment.

        Includes modules directly in the environment and inside all folders.

        Returns:
            A dict mapping test module names to TestModule objects.
        """
        all_test_modules = {}

        # Fetch test modules directly in this test environment
        for tm_name, tm_inst in self.test_modules.fetch_test_modules().items():
            all_test_modules[tm_name] = tm_inst

        # Recursively fetch test modules from all folders
        for folder_inst in self.folders.fetch_test_setup_folders().values():
            for tm_name, tm_inst in self.__fetch_test_modules_from_folder(folder_inst).items():
                all_test_modules[tm_name] = tm_inst

        return all_test_modules

    def get_test_module_tree(self) -> list[TestTreeNode]:
        """Returns the folders and test modules of this environment as a hierarchy.

        Each test module node holds its test groups and test cases (see
        TestModule.get_test_tree). Folders are returned before the modules placed
        directly in the environment, because CANoe exposes them as separate
        collections and the interleaved order of the test setup is not available.

        Returns:
            list[TestTreeNode]: Top-level folder and module nodes.
        """
        nodes = [self.__folder_tree_node(folder) for folder in self.folders.iter_items()]
        nodes.extend(self.__module_tree_node(tm) for tm in self.test_modules.iter_items())
        return nodes

    def __folder_tree_node(self, folder: 'TestSetupFolderExt') -> TestTreeNode:
        children = [self.__folder_tree_node(sub) for sub in folder.folders.iter_items()]
        children.extend(self.__module_tree_node(tm) for tm in folder.test_modules.iter_items())
        return TestTreeNode(
            kind=TestTreeNodeKind.FOLDER,
            name=folder.name,
            enabled=folder.enabled,
            children=tuple(children),
        )

    @staticmethod
    def __module_tree_node(module: TestModule) -> TestTreeNode:
        # The module wrapper is temporary, so drop its event sink instead of leaving it in the session.
        try:
            children = tuple(module.get_test_tree())
        finally:
            module.release_events()
        return TestTreeNode(
            kind=TestTreeNodeKind.MODULE,
            name=module.name,
            enabled=module.enabled,
            children=children,
        )

    def __fetch_test_modules_from_folder(self, folder: 'TestSetupFolderExt') -> dict:
        """Recursively fetches test modules from a TestSetupFolderExt object."""
        all_test_modules = {}

        # Fetch test modules directly in this folder
        for tm_name, tm_inst in folder.test_modules.fetch_test_modules().items():
            all_test_modules[tm_name] = tm_inst

        # Recursively fetch test modules from sub-folders
        for sub_folder_inst in folder.folders.fetch_test_setup_folders().values():
            for tm_name, tm_inst in self.__fetch_test_modules_from_folder(sub_folder_inst).items():
                all_test_modules[tm_name] = tm_inst

        return all_test_modules

    def add_test_module(self, full_name: str, name: str | None = None) -> TestModule:
        """Adds a test module to the test environment.

        Uses the recommended TestModules COM object (preferred over the
        deprecated TestSetupItems object).

        The path can be absolute or relative to the current CANoe configuration.

        Args:
            full_name: The path of the CAPL program (.can) or the XML test description
                       (.tse/.stse/.vxt) for the test module. This must be a valid file path,
                       not a module name.
            name: Optional custom name for the test module. If not None, the module
                  is renamed immediately after being added.

        Returns:
            The newly created TestModule object.

        Raises:
            FileNotFoundError: If the given path does not exist.
        """
        module = self.test_modules.add(full_name)
        if name is not None:
            module.name = name
        return module

    def add_folder(self, name: str) -> 'TestSetupFolderExt':
        """Adds a folder to the test environment.

        Uses the recommended TestSetupFolders COM object (preferred over the
        deprecated TestSetupItems object).

        Args:
            name: The name of the new folder.

        Returns:
            The newly created TestSetupFolderExt object.
        """
        return self.folders.add(name)
