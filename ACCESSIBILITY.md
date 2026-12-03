# Accessibility

QueryGate is a command-line tool and Python library, and it aims to work well with screen readers and other
assistive technology.

- Output is plain text with no colour, so nothing depends on colour to be understood. Verdicts are spelled out
  (`OK`, `WARNING`, `INVALID`, `ERROR`) and also returned as exit codes.
- `--json` gives structured output for tools that read results programmatically.
- Messages are written as full sentences in plain language rather than bare error codes.
- The README demo GIF is illustrative only; every command it shows is also written out as text.

If something in QueryGate's output or docs is hard to use with your setup, please open an issue and describe
what you use and what got in the way.
