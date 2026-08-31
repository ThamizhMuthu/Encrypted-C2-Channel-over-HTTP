# Project Roadmap — C2 Demo

## Active Tasks

### 1. Add Encryption Support (Agent ↔ Server)

- [ ] Create `server/crypto.py` module with AES-256-CBC helpers.
- [ ] Add pre-shared AES key configuration to the server.
- [ ] Update `server/app.py` to decrypt agent requests and encrypt responses.
- [ ] Update `agent/agent_template.py` to embed AES key and crypto functions.
- [ ] Modify agent `beacon()` to encrypt outgoing payloads.
- [ ] Modify agent `main()` to decrypt incoming command responses.
- [ ] Test that Wireshark shows encrypted traffic only.
- [ ] Add unit tests for encryption round-trip.

### 2. Compile Python Agent to Native Binary

- [x] Add Nuitka to `requirements.txt`.
- [x] Create `build_agent.bat` for Windows single-file `.exe` builds.
- [x] Create `build_agent.sh` for Linux single-file ELF builds.
- [x] Create `agent_build.py` cross-platform helper script.
- [ ] Install a C compiler on the build machine (MSVC/MinGW for Windows, gcc for Linux).
- [ ] Test compiling a generated `agent.py` on Windows.
- [ ] Test compiling a generated `agent.py` on Linux.
- [ ] Verify the compiled binary runs on a target machine without Python installed.
- [ ] (Optional) Update the `Create Agent` web page to trigger binary compilation.

## Future Enhancements

- [ ] Increase jitter range to ±20–40%.
- [ ] Add exponential backoff on connection failures.
- [ ] Implement beacon detector with statistical analysis.
- [ ] Add detection dashboard with interval histograms.
- [ ] Support multiple command types (shell, sysinfo, screenshot, etc.).
- [ ] Add authentication between agent and server.
- [ ] Improve web UI styling and real-time updates.

---

Last updated: July 2026
