Option Explicit

Dim shell
Dim fso
Dim scriptDir
Dim pythonwCmd

Set shell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")

scriptDir = fso.GetParentFolderName(WScript.ScriptFullName)
pythonwCmd = "cmd /c cd /d """ & scriptDir & """ && pythonw.exe ""hide-tbh.py"""

' 0 = hidden window, False = do not wait for completion.
shell.Run pythonwCmd, 0, False