"""Values shared by exploration and operation code that must not import each other (exploration never imports the permission-prompt module)."""
# System packages that own runtime-permission and installer dialogs on stock and Google Android builds. Another vendor's controller package is not listed here:
# a dialog from it is treated as another package's window (never operated, reported as left_app); pass `permission_packages=` to GraphExplorer to add one.
PERMISSION_PACKAGES = ("com.google.android.permissioncontroller", "com.android.permissioncontroller", "com.android.packageinstaller")
