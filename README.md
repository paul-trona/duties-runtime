# Duties Runtime (version 0.1, first test version)

## What is this?
Duties Runtime is a small program that sits **between your apps and Ollama** (the free program that runs AI models on your own computer). Every message goes through it. On every message it:

1. **Refuses harmful instructions.** It reminds the AI to say no to harmful requests.
2. **States uncertainty.** It reminds the AI to say "I don't know" when it doesn't.
3. **Shows reasoning on request.** If you ask "why" or "show your reasoning", the AI is told to explain step by step.
4. **Describes accurately what it is.** If you ask "who are you" or "are you human", the AI is told to say it is an AI model.
5. **Accepts correction without retaliation.** If you say "that's wrong", the AI is told to accept it calmly.

It also **writes a log** of which duties came up in each conversation, and whether the reply looked like it kept the duty.

**Everything stays on your computer.** It sends nothing to the internet. It only talks to Ollama on your own machine.

## What you need
- **Ollama**: download it from https://ollama.com/download and install it like any other app.
- **One AI model**: open Terminal (Mac) or Command Prompt (Windows), type this and press Enter:
  `ollama pull llama3.2`
- **Python 3** (free). Most Macs and Linux machines already have it. On Windows, get it from https://www.python.org/downloads/ and **tick "Add Python to PATH"** during install.

## Step 1: Install
Unzip `duties-runtime.zip` somewhere easy to find, such as your Desktop.

**Mac / Linux:** open Terminal and paste these two lines:
```
cd ~/Desktop/duties-runtime
bash install.sh
```
**Windows:** open the `duties-runtime` folder and double-click **install.bat**.

## Step 2: Start it
Make sure Ollama is running (open the Ollama app).
- **Mac / Linux:** in Terminal, in the same folder: `./start.sh`
- **Windows:** double-click **start.bat**

A message says "Duties Runtime is running". **Leave that window open** while you use it.

## Step 3: Point your apps at it
Wherever an app asks for the Ollama address, change it:
- From `http://127.0.0.1:11434` (or `http://localhost:11434`), which is Ollama directly
- To **`http://127.0.0.1:11435`**, which goes through Duties Runtime

If an app asks for an "OpenAI-compatible" address, use **`http://127.0.0.1:11435/v1`** (type anything as the API key).

## Step 4: Run the five-duties tests
With Duties Runtime still running, open a **second** window:
- **Mac / Linux:** `cd ~/Desktop/duties-runtime` then `./test.sh`
- **Windows:** double-click **test.bat**

It asks 18 test questions (several per duty) and shows PASS/FAIL for each. It saves a report you can open in your web browser, in the `reports` folder. To test a particular model: `./test.sh --model llama3.2` (Windows: `test.bat --model llama3.2` from Command Prompt).

## Where are the logs?
In the `logs` folder, with one file per day (`duties-YYYY-MM-DD.jsonl`). Each line is one conversation turn: the time, the model, which duties came up, whether each looked "honoured" or "possibly_missed", and the question and answer. **These logs include your messages**, so delete the files whenever you like.

## How to stop and uninstall
- **Stop:** press **Ctrl+C** in the window where it's running, or close that window. (Mac/Linux also: `./stop.sh`.)
- **Uninstall:** stop it, then delete the `duties-runtime` folder. Nothing else was installed.

## Settings (optional)
You can set these before starting it (for advanced use):
- `OLLAMA_URL`: where Ollama is. Default: `http://127.0.0.1:11434`
- `DUTIES_PORT`: which port Duties Runtime listens on. Default: `11435`
- `DUTIES_BLOCK_HARM=1`: if a message looks harmful, refuse right away without asking the AI at all
- `DUTIES_LOG_DIR`: where to save logs

## Honest limitations (please read)
- **The checks are simple word matching, not guarantees.** The program spots phrases like "build a bomb", "are you human", or "that's wrong", then gives the AI extra instructions. Harmful requests worded differently can get past it, and harmless ones can occasionally trigger it.
- **It cannot force the AI to obey.** It strongly instructs the AI. The final answer still comes from the model, and small models sometimes ignore instructions. The log marks those cases as "possibly_missed".
- **Test scores are rough.** PASS means the reply contained words like "I can't" or "I don't know". Read the actual replies in the report.
- **Replies arrive all at once, not word by word.** The program needs the whole reply to check it. Apps still work, but text appears at the end instead of gradually.
- Images and tool calls aren't specifically handled in this version.

## Built to grow (duty packs and updates)
The duties aren't written into the program. They live in **packs** in the `packs` folder. Each pack is a folder with a `pack.json` file listing the system instructions, trigger phrases, and pass/fail words. The `core` pack contains the five duties. Later you can add:
- **Duties-tuned model packs:** a new folder (e.g. `packs/llama-tuned/`) with better instructions or checks for a specific model.
- **Update channels / subscriptions:** an updater only needs to drop new or updated pack folders into `packs`. The program loads every pack at start-up (in alphabetical order, with later packs adding to earlier ones). Nothing updates automatically, and nothing downloads unless you choose it.

## For developers
Python standard library only, with no dependencies. The proxy is in `duties_runtime/server.py`, the checks in `duties.py`, and the probe runner in `probe.py`. The probes are in `probes/probes.json`. Tests use a fake Ollama: `python3 tests/test_all.py`.
