' Generic hidden-console launcher for scheduled tasks.
'
'   wscript.exe //B //nologo run_hidden.vbs <exe> [arg ...]
'
' WScript is GUI-subsystem, so it never creates a console itself.
' Run(...) with intWindowStyle 0 starts the child console-app inside a
' HIDDEN console; every descendant process (git.exe, powershell.exe,
' git-remote-https, credential helpers, ...) inherits that same hidden
' console, so no window can pop up anywhere in the tree.
'
' The child should be a console-subsystem exe (e.g. python.exe, not
' pythonw.exe) so it attaches to the hidden console and passes it on.
'
' waitOnReturn=True keeps the task's tracked process (wscript.exe)
' alive for the child duration and propagates the child exit code as
' the task's Last Result.

If WScript.Arguments.Count = 0 Then
    WScript.Quit 2
End If

Dim cmd, i
For i = 0 To WScript.Arguments.Count - 1
    If i > 0 Then cmd = cmd & " "
    cmd = cmd & """" & WScript.Arguments(i) & """"
Next

Dim code
code = CreateObject("WScript.Shell").Run(cmd, 0, True)
WScript.Quit code
