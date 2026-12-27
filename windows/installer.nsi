Unicode True
RequestExecutionLevel user
Name "DayCompass"
OutFile "..\DayCompass-Setup.exe"
InstallDir "$LOCALAPPDATA\Programs\DayCompass"
Icon "DayCompass.ico"
UninstallIcon "DayCompass.ico"
SetCompressor /SOLID lzma
VIProductVersion "0.3.0.4"
VIAddVersionKey "ProductName" "DayCompass"
VIAddVersionKey "FileDescription" "DayCompass Setup"
VIAddVersionKey "FileVersion" "0.3.0-rc.4"
VIAddVersionKey "LegalCopyright" "DayCompass"

!include "MUI2.nsh"
!include "x64.nsh"
!define APPKEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\DayCompass"
!define MUI_ICON "DayCompass.ico"
!define MUI_UNICON "DayCompass.ico"
!define MUI_WELCOMEPAGE_TEXT "Install DayCompass for this Windows account and add shortcuts to the Start menu and desktop. Microsoft Edge WebView2 Runtime is required.$\r$\n$\r$\nYour journal stays in your local Windows profile. If upgrading from 0.1, export your browser backup first and restore it in the new app."
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_INSTFILES
!define MUI_FINISHPAGE_RUN "$INSTDIR\DayCompass.exe"
!insertmacro MUI_PAGE_FINISH
!define MUI_UNCONFIRMPAGE_TEXT_TOP "DayCompass will remove the installed program, shortcuts and its startup entry. Your profiles, recovery copies and local settings will remain on this PC."
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"

!macro checkClosed
  FindWindow $0 "DayCompass.Main"
  StrCmp $0 0 closed
  MessageBox MB_OK|MB_ICONINFORMATION "Exit DayCompass from its system tray menu before continuing." /SD IDOK
  Abort
  closed:
!macroend

Function .onInit
  ${IfNot} ${RunningX64}
    MessageBox MB_OK|MB_ICONSTOP "DayCompass requires 64-bit Windows." /SD IDOK
    Abort
  ${EndIf}
  !insertmacro checkClosed
FunctionEnd

Function un.onInit
  !insertmacro checkClosed
FunctionEnd

Section
  SetOutPath "$INSTDIR"
  File "..\DayCompass.exe"
  File "Third-Party-Notices.txt"
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  CreateShortcut "$SMPROGRAMS\DayCompass.lnk" "$INSTDIR\DayCompass.exe"
  CreateShortcut "$DESKTOP\DayCompass.lnk" "$INSTDIR\DayCompass.exe"
  WriteRegStr HKCU "${APPKEY}" "DisplayName" "DayCompass"
  WriteRegStr HKCU "${APPKEY}" "DisplayVersion" "0.3.0-rc.4"
  WriteRegStr HKCU "${APPKEY}" "DisplayIcon" "$INSTDIR\DayCompass.exe"
  WriteRegStr HKCU "${APPKEY}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
  WriteRegDWORD HKCU "${APPKEY}" "NoModify" 1
  WriteRegDWORD HKCU "${APPKEY}" "NoRepair" 1
SectionEnd

Section "Uninstall"
  Delete "$SMPROGRAMS\DayCompass.lnk"
  Delete "$DESKTOP\DayCompass.lnk"
  Delete "$INSTDIR\DayCompass.exe"
  Delete "$INSTDIR\Third-Party-Notices.txt"
  Delete "$INSTDIR\Uninstall.exe"
  RMDir "$INSTDIR"
  DeleteRegKey HKCU "${APPKEY}"
  ReadRegStr $0 HKCU "Software\Microsoft\Windows\CurrentVersion\Run" "DayCompass"
  StrCmp $0 '"$INSTDIR\DayCompass.exe" --tray' 0 +2
  DeleteRegValue HKCU "Software\Microsoft\Windows\CurrentVersion\Run" "DayCompass"
  ; Leave the user's journal and settings intact.
SectionEnd
