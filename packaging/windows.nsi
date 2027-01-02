; Ukiwa-Setup-x86_64.exe, for this user only. packaging/bundle.py gives BUNDLE, VERSION and OUT.
; Silent: /S (with /NOTRANSLATION to leave the translation out). An update from inside Study adds /REOPEN, which opens
; Study again, and /OVERLAY, which starts the overlay again (ukiwa/update.py).
Unicode true
ManifestDPIAware true
RequestExecutionLevel user
SetCompressor /SOLID lzma
!include MUI2.nsh
!include FileFunc.nsh
!include x64.nsh
Name "Ukiwa"
OutFile "${OUT}"
; The folder and the key keep the first name, so that an update replaces what was there (ukiwa/before.py).
InstallDir "$LOCALAPPDATA\Programs\Yomibento"
ShowInstDetails show
ShowUninstDetails show
BrandingText "Ukiwa ${VERSION}"
!define KEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\Yomibento"
!define MUI_ICON "${BUNDLE}\overlay\native\icon.ico"
!define MUI_UNICON "${BUNDLE}\overlay\native\icon.ico"
!define MUI_ABORTWARNING
!define MUI_COMPONENTSPAGE_SMALLDESC
!define MUI_FINISHPAGE_NOAUTOCLOSE
!define MUI_FINISHPAGE_RUN
!define MUI_FINISHPAGE_RUN_TEXT "$(OpenStudy)"
!define MUI_FINISHPAGE_RUN_FUNCTION OpenStudy
!insertmacro MUI_PAGE_COMPONENTS
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE English
!insertmacro MUI_LANGUAGE PortugueseBR

LangString Translation ${LANG_ENGLISH} "Automatic translation"
LangString Translation ${LANG_PORTUGUESEBR} "Tradução automática"
LangString AboutMain ${LANG_ENGLISH} "The overlay and Ukiwa Study. Downloads about 250 MB."
LangString AboutMain ${LANG_PORTUGUESEBR} "O overlay e o Ukiwa Study. Baixa cerca de 250 MB."
LangString AboutTranslation ${LANG_ENGLISH} "Japanese to English. Downloads about 1 GB, keeps 270 MB. For research only, not commercial use."
LangString AboutTranslation ${LANG_PORTUGUESEBR} "Do japonês para o inglês. Baixa cerca de 1 GB e guarda 270 MB. Só para pesquisa, sem uso comercial."
LangString Downloading ${LANG_ENGLISH} "Downloading and preparing. This takes a few minutes."
LangString Downloading ${LANG_PORTUGUESEBR} "Baixando e preparando. Isso leva alguns minutos."
LangString Incomplete ${LANG_ENGLISH} "Something could not be installed. Check your connection and run this installer again: it continues from where it stopped."
LangString Incomplete ${LANG_PORTUGUESEBR} "Alguma parte não pôde ser instalada. Confira a sua conexão e abra este instalador de novo: ele continua de onde parou."
LangString Only64 ${LANG_ENGLISH} "Ukiwa needs 64-bit Windows 10 or 11."
LangString Only64 ${LANG_PORTUGUESEBR} "O Ukiwa precisa do Windows 10 ou 11 de 64 bits."
LangString OpenStudy ${LANG_ENGLISH} "Open Ukiwa Study"
LangString OpenStudy ${LANG_PORTUGUESEBR} "Abrir o Ukiwa Study"

; Only what runs from our folders: a program that runs cannot be replaced.
!macro STOP
  nsExec::Exec '"$LOCALAPPDATA\yomibento\bin\ukiwa.exe" quit'
  Pop $0
  nsExec::Exec '"$LOCALAPPDATA\yomibento\bin\yomibento.exe" quit' ; its name until 0.3.0
  Pop $0
  ; This installer is a 32-bit program and so is the PowerShell it gets, whose Get-Process has no paths for 64-bit programs.
  nsExec::Exec `powershell -NoProfile -Command "Get-CimInstance Win32_Process | Where-Object { $$_.ExecutablePath -like '$INSTDIR\*' -or $$_.ExecutablePath -like '$LOCALAPPDATA\yomibento\*' } | ForEach-Object { Stop-Process -Force -Id $$_.ProcessId -ErrorAction SilentlyContinue }"`
  Pop $0
  Sleep 1000
!macroend

Section "Ukiwa" Main
  SectionIn RO
  !insertmacro STOP
  RMDir /r "$INSTDIR"
  SetOutPath "$INSTDIR"
  SetDetailsPrint none
  File /r "${BUNDLE}\*.*"
  SetDetailsPrint both
  WriteUninstaller "$INSTDIR\uninstall.exe"
  WriteRegStr HKCU "${KEY}" DisplayName "Ukiwa"
  WriteRegStr HKCU "${KEY}" DisplayVersion "${VERSION}"
  WriteRegStr HKCU "${KEY}" DisplayIcon "$INSTDIR\overlay\native\icon.ico"
  WriteRegStr HKCU "${KEY}" URLInfoAbout "https://github.com/betoweber/ukiwa"
  WriteRegStr HKCU "${KEY}" UninstallString '"$INSTDIR\uninstall.exe"'
  WriteRegStr HKCU "${KEY}" QuietUninstallString '"$INSTDIR\uninstall.exe" /S'
  WriteRegDWORD HKCU "${KEY}" NoModify 1
  WriteRegDWORD HKCU "${KEY}" NoRepair 1
SectionEnd

Section "$(Translation)" Translate
SectionEnd

Section "-Downloads"
  DetailPrint "$(Downloading)"
  StrCpy $1 ""
  ${IfNot} ${SectionIsSelected} ${Translate}
    StrCpy $1 " --no-translation"
  ${EndIf}
  nsExec::ExecToLog '"$INSTDIR\python\python.exe" -u "$INSTDIR\install.py"$1'
  Pop $0
  ${If} $0 != 0
    SetErrorLevel 3
    MessageBox MB_OK|MB_ICONEXCLAMATION "$(Incomplete)" /SD IDOK
  ${EndIf}
SectionEnd

Section "-Again"
  ${GetParameters} $2
  SetOutPath "$INSTDIR"
  ClearErrors
  ${GetOptions} $2 "/OVERLAY" $1
  ${IfNot} ${Errors}
    Exec '"$LOCALAPPDATA\yomibento\bin\ukiwa.exe" background'
  ${EndIf}
  ClearErrors
  ${GetOptions} $2 "/REOPEN" $1
  ${IfNot} ${Errors}
    Exec '"$LOCALAPPDATA\yomibento\venv\Scripts\pythonw.exe" -m ukiwa reopen'
  ${EndIf}
  ClearErrors
SectionEnd

!insertmacro MUI_FUNCTION_DESCRIPTION_BEGIN
  !insertmacro MUI_DESCRIPTION_TEXT ${Main} "$(AboutMain)"
  !insertmacro MUI_DESCRIPTION_TEXT ${Translate} "$(AboutTranslation)"
!insertmacro MUI_FUNCTION_DESCRIPTION_END

Function .onInit
  ${IfNot} ${RunningX64}
    MessageBox MB_OK|MB_ICONSTOP "$(Only64)" /SD IDOK
    Abort
  ${EndIf}
  ${GetParameters} $0
  ClearErrors
  ${GetOptions} $0 "/NOTRANSLATION" $1
  ${IfNot} ${Errors}
    !insertmacro UnselectSection ${Translate}
  ${EndIf}
FunctionEnd

Function OpenStudy
  ExecShell "open" "$SMPROGRAMS\Ukiwa Study.lnk"
FunctionEnd

Section Uninstall
  !insertmacro STOP
  nsExec::ExecToLog '"$INSTDIR\python\python.exe" -u "$INSTDIR\install.py" --remove'
  Pop $0
  SetOutPath "$TEMP"
  RMDir /r "$INSTDIR"
  DeleteRegKey HKCU "${KEY}"
SectionEnd
