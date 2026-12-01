# Record the README demo with charmbracelet/vhs:  vhs demo/demo.tape
# Run from the repository root with the LLM extra installed (pip install "querygate-spark[llm]")
# and a model + API key in the environment or ./.env (e.g. QUERYGATE_MODEL, GEMINI_API_KEY).
# demo/render_gif.py produces an equivalent GIF with only Pillow, if vhs is not available.

Output demo/querygate-demo.gif

Set Shell "bash"
Set FontSize 16
Set Width 1000
Set Height 500
Set Padding 18
Set TypingSpeed 40ms
Set Theme "OneDark"

Hide
Type "export QUERYGATE_ENV_FILE=$PWD/.env; cd demo && clear"
Enter
Show

Sleep 500ms
Type "cat revenue.sql"
Enter
Sleep 1.5s

Type "querygate check --mode rules revenue.sql churn.sql"
Enter
Sleep 3s

Type "echo $?"
Enter
Sleep 2.5s

Type "clear"
Enter
Sleep 300ms
Type "cat fanout.sql"
Enter
Sleep 1.5s

Type "querygate check --mode rules fanout.sql"
Enter
Sleep 2s

Type "querygate check --mode llm --suggest fanout.sql"
Enter
Wait+Screen@15s /mode: llm/
Sleep 4s
