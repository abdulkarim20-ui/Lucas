# Design Decisions

> Designed and implemented by Abdulkarim as a privacy-first, local-first desktop utility.

This document explains key technical decisions made in the Lucas project, the rationale behind them, and trade-offs considered.

---

## Face Matching Strategy

**Decision**: Use `face_recognition.compare_faces()` with default tolerance (0.6)

**Rationale**:
- Prioritizes **recall over precision** for better user satisfaction
- Leverages the library's optimized decision boundary rather than custom distance thresholds
- Default tolerance (0.6) aligns with `face_recognition` library's battle-tested value

**Trade-off**: May produce more false positives than stricter thresholds, but users prefer finding all matches and filtering manually over missing photos

**Alternative Considered**: Using `face_distance()` with custom threshold (0.5) was initially implemented but reduced recall too much based on user testing

---

## Why Offline / No Cloud?

**Decision**: All face recognition runs locally, no external API calls

**Rationale**:
- **Privacy-first design** - user photos never leave their device
- No dependency on internet connectivity
- No subscription costs or API rate limits
- Complete data sovereignty for users

**Trade-off**: Limited to CPU processing (slower than GPU cloud services), but privacy benefit outweighs performance cost

---

## Threading Model

**Decision**: Single background thread for face scanning, not multi-threaded image processing

**Rationale**:
- **Simpler state management** - one scan at a time prevents race conditions
- **Predictable UI behavior** - progress updates are sequential and accurate
- **Easier pause/resume logic** - single thread with event-based pausing
- Sufficient performance for typical use cases (hundreds to thousands of images)

**Trade-off**: Could be faster with parallel processing, but complexity increase isn't justified for current scope

**Future Enhancement**: Can add worker pool pattern if needed without breaking architecture

---

## Configuration Management

**Decision**: YAML-based configuration with code defaults fallback

**Rationale**:
- **Deployment flexibility** - easy to adjust settings without code changes
- **Graceful degradation** - works even if PyYAML not installed or config file missing
- **Single source of truth** for tunable parameters (tolerance, ports, UI dimensions)

**Trade-off**: Adds slight startup overhead for file parsing, but negligible in practice

---

## State Management Pattern

**Decision**: Use `ScanState` enum instead of boolean flags (`is_running`, `is_paused`)

**Rationale**:
- **Prevents impossible states** - can't be both running and paused simultaneously
- **Clearer intent** - `state == ScanState.RUNNING` more readable than `is_running and not is_paused`
- **Easier state machine reasoning** - explicit transitions between IDLE → RUNNING → PAUSED → COMPLETED
- Added backward-compatible properties for existing code

**Trade-off**: Slightly more code than boolean flags, but significant maintenance benefit

---

## File Sharing Server

**Decision**: Keep Waitress server running rather than start/stop per share

**Rationale**:
- **Graceful shutdown complexity** - Waitress doesn't support easy thread-based shutdown
- **Performance** - avoiding repeated server initialization overhead
- **Security acceptable** - server only accessible on local network, serves one file at a time

**Trade-off**: Port remains bound even when not sharing, but port is configurable and only locally accessible

**Alternative Considered**: Process-based server with proper shutdown would be cleaner but adds significant complexity

---

## Logging Infrastructure

**Decision**: Centralized logger with file + console output, no print() statements

**Rationale**:
- **Production-ready practice** - proper log levels, timestamps, structured formatting
- **Debugging capability** - persistent logs for troubleshooting user issues
- **Professional signal** - demonstrates understanding of observability

**Implementation Note**: Config loading error uses `print()` to avoid circular dependency (logger imports config), which is acceptable bootstrap pattern

---

## UI/Logic Separation

**Decision**: Strict separation - UI components don't import face recognition logic

**Rationale**:
- **Testability** - backend can be tested without GUI dependencies
- **Maintainability** - face matching algorithm changes don't affect UI code
- **Clean architecture** - follows single responsibility principle

**Communication Pattern**: Callbacks and events, not direct method calls from service to UI

---

## Test Strategy

**Decision**: Focused unit tests on core logic, not comprehensive coverage

**Rationale**:
- **Demonstrates testing capability** without over-engineering
- **High-value test cases** - edge cases like no face detected, empty folders
- **Resource efficiency** - face recognition tests are slow, so select carefully

**Trade-off**: Not exhaustive coverage, but sufficient to show quality mindset

---

## Why CustomTkinter?

**Decision**: Desktop GUI with CustomTkinter instead of web-based UI

**Rationale**:
- **No server required** for UI (Flask only used for file sharing)
- **Native feel** - integrates with OS file dialogs, system tray
- **Offline-first** - works without internet (consistent with privacy theme)
- Modern dark theme matches contemporary UI expectations

**Alternative Considered**: Electron or web UI would be cross-platform but heavier and requires bundling

---

## Dependencies Philosophy

**Decision**: Minimal dependencies, prefer standard library where reasonable

**Current Dependencies**:
- `face_recognition` - core functionality, no alternative
- `CustomTkinter` - modern UI, lightweight
- `Flask + Waitress` - minimal web stack for file sharing
- `qrcode` - single-purpose, small footprint
- `pyyaml` - optional, graceful degradation if missing

**Rationale**: Smaller attack surface, easier installation, fewer breaking changes
