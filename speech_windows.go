package main

import (
	"context"
	"os/exec"
	"path/filepath"
	"strings"
	"syscall"
	"time"

	"github.com/lxn/win"
	"golang.org/x/sys/windows"
)

// Windows PowerShell 5 hosts the desktop .NET Framework System.Speech API.
// The command text is constant. The journal and assistant text are never
// interpolated into a script or sent via command-line arguments.
const speechSetup = `
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Speech
$utf8 = [System.Text.UTF8Encoding]::new($false)
`
const speakScript = speechSetup + `
$voice = [System.Speech.Synthesis.SpeechSynthesizer]::new()
try {
 $voice.SetOutputToDefaultAudioDevice()
 $reader = [System.IO.StreamReader]::new([Console]::OpenStandardInput(),$utf8)
 $voice.Speak($reader.ReadToEnd())
} finally {
 $voice.Dispose()
}
`

// SpeechRecognitionEngine is the in-process desktop recognizer. Use a
// single blocking Recognize call, never continuous or shared recognition.
const listenScript = speechSetup + `
$engine = [System.Speech.Recognition.SpeechRecognitionEngine]::new()
try {
 $engine.LoadGrammar([System.Speech.Recognition.DictationGrammar]::new())
 $engine.SetInputToDefaultAudioDevice()
 $result = $engine.Recognize([TimeSpan]::FromSeconds(8))
 if ($null -ne $result) {
  $writer = [System.IO.StreamWriter]::new([Console]::OpenStandardOutput(),$utf8)
  $writer.Write($result.Text)
  $writer.Flush()
 }
} finally {
 $engine.Dispose()
}
`

type speechResult struct{ action, text string }
type speechSession struct {
	cancel context.CancelFunc
	result chan speechResult
}

func (s *speechSession) stopVoice() {
	if s.cancel != nil {
		s.cancel()
	}
	*s = speechSession{}
}

func (d *desktop) startVoice(listen bool, text string) {
	d.stopVoice()
	if !d.ready || (!listen && strings.TrimSpace(text) == "") {
		return
	}
	script, timeout := speakScript, 90*time.Second
	problem := speechResult{"error", "Windows couldn't play the reply. Check your installed desktop voices and sound output."}
	if listen {
		script, timeout = listenScript, 20*time.Second
		problem = speechResult{"voiceError", "Local dictation is unavailable. Check Windows microphone access and installed speech languages, or type instead."}
		text = ""
	}
	system, err := windows.GetSystemDirectory()
	if err != nil {
		d.action(problem.action, problem.text)
		return
	}
	ctx, cancel := context.WithTimeout(context.Background(), timeout)
	result := make(chan speechResult, 1)
	d.speechSession = speechSession{cancel, result}
	hwnd := d.window
	d.voiceWorkers.Go(func() {
		defer cancel()
		path := filepath.Join(system, "WindowsPowerShell", "v1.0", "powershell.exe")
		cmd := exec.CommandContext(ctx, path, "-NoLogo", "-NoProfile", "-NonInteractive", "-Command", script)
		cmd.WaitDelay = time.Second
		cmd.Dir = system
		cmd.SysProcAttr = &syscall.SysProcAttr{HideWindow: true, CreationFlags: windows.CREATE_NO_WINDOW}
		cmd.Stdin = strings.NewReader(text)
		output, err := cmd.Output()
		event := speechResult{"speechEnded", ""}
		if err != nil {
			event = problem
		} else if listen {
			words := strings.TrimSpace(string(output))
			if words == "" {
				event = speechResult{"voiceError", "No speech detected. Try again or type your question."}
			} else {
				event = speechResult{"voice", words}
			}
		}
		// Only the UI thread calls WebView2. A cancelled session's channel
		// becomes unreachable so an old transcript cannot enter a new profile.
		result <- event
		win.PostMessage(hwnd, speechEvent, 0, 0)
	})
}

func (d *desktop) finishVoice() {
	select {
	case event := <-d.result:
		d.stopVoice()
		if event.action != "" {
			d.action(event.action, event.text)
		}
	default:
	}
}
