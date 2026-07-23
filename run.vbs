Set WshShell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")

scriptDir = fso.GetParentFolderName(WScript.ScriptFullName)
WshShell.CurrentDirectory = scriptDir

' 💡 2초 뒤 알아서 사라지는 안내 팝업 메시지 (시각적 피드백)
WshShell.Popup "🚀 AI 검색기를 시작하는 중입니다." & vbCrLf & "잠시만 기다려 주세요...", 2, "MySorter 실행", 64

' 백그라운드에서 Streamlit 실행
WshShell.Run "pythonw -m streamlit run app.py", 0, False