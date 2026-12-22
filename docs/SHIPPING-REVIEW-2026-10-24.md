# Shipping software and operations review — 24 October 2026

The owner confirms that hardware is made, firmware is loaded and shipping has started. Hardware is fixed for this review. The best next investment is reliable recovery, consistent customer instructions and repeatable production software, followed by measured interface improvements.

Reviewed checkout: `7b0d9dc` (beta 3 development). Compared against local `codex/release-0.3.0` (beta-2-based stable). Release status here comes from repository records and local refs, not a fresh check of hosted GitHub assets. The precise firmware mix already shipped is unknown. No board was probed, flashed or power-cycled, and no firmware, supplied hardware files or published assets were changed.

## Understanding the product

This is a self-contained 64-pixel light with local touch controls and an ESP32-hosted phone interface. S3 and C3 have distinct pin maps but share the product logic. Home Wi-Fi is optional; internet supports time synchronization and signed firmware downloads. There is no account/backend requirement for play.

Startup establishes an estimated power ceiling before networking. Computer USB retains the 400 mA ceiling. Lighting combines preset/custom colour, effects, current limiting, ambient gain and user brightness. Sunrise temporarily overrides ordinary sleep/ambient dimming while retaining current limits. Voltage sampling stops after startup: diagnostics are estimates and startup observations, not continuous electrical measurements.

The catalog has 81 stable storage slots, 79 selectable supplied dragons, eight creations and four profiles including protected All. Library writes alternate between verified snapshots; mutations carry profile/generation context. Updates use signed metadata and an inactive application slot. Backup restore uses a persistent redo journal across several NVS namespaces. The newer parent password is intentionally a shared deliberate-action gate, not a private household secret; changing that product choice is outside this review.

These are useful foundations. Preserve catalog IDs, migration behavior, All protection, current limits, the network-event locking build option and the distinction between physical and simulated evidence.

## Priorities

| Priority | Finding | Affected area | Evidence |
| --- | --- | --- | --- |
| High | Customer instructions describe removed login/recovery behavior | Shipping setup/support | Source and documentation disagree |
| High | No reconnection after a successful Wi-Fi session drops | Stable and beta | Firmware control-flow inspection |
| High | Update compatibility does not protect calibrated units | Beta 3 to stable; future releases | Actual route simulation plus release comparison |
| High | Rollback is attempted on ordinary unhealthy boots too | Stable and beta | Actual Arduino-only loop; absent from native coverage |
| Medium | Production flasher has weaker identity/validation requirements than recovery | Manufacturing | Tool call paths |
| Medium | Invalid restore journal prevents normal setup indefinitely | Stable and beta | Actual restore-handler simulation |
| Medium | Clean Python test dependencies are undeclared in CI | Reproducibility | Imports and workflow inspection |
| Medium | Offline update needs thousands of request/response exchanges | Updating | Source and size calculation |
| Medium | No simple customer diagnostic export | Support | API/serial comparison |
| Lower | Polling, page transfer and render work can be reduced | Efficiency | Source and compression measurement |

### 1. Align customer instructions with the shipped release

`docs/USER-MANUAL.md:62` still asks for browser username `parent`; `tools/build_setup_card.py:60` prints the same instruction. The current page permits ordinary play without login and unlocks Parent settings with `dragon123`. The manual's recovery sequence and card generator (`build_setup_card.py:71`) tell customers to hold touch until purple appears. Current `DragonWeb::begin()` opens setup Wi-Fi at every startup; the obsolete gesture/purple sequence is gone.

README also combines stable 0.3.0, beta 3 and a bold “current” 0.2.4 description, and says updates/backups are unimplemented. `FIRMWARE-RELEASES.md` says there is no stable 0.3.0, contradicting the newer checkpoint. Several architecture/test counts are historical.

**Action:** publish one clearly versioned shipping guide, then regenerate/review the manual, card and labels together. Keep the existing printed QR destination working. Explain power-cycle setup, optional home Wi-Fi, the 15-second handover, parent unlock and the bottom power-only connector. For customers already shipped older cards, place the correction at the existing guide destination. Preserve older release instructions in an explicitly historical section.

**Acceptance:** a person unfamiliar with the project completes setup using only the printed card and current hosted guide on iPhone and Android. Confirm which firmware each instruction applies to. This review did not verify the currently hosted PDF.

### 2. Recover home Wi-Fi without restarting the lamp

`DragonWeb.h` disables auto-reconnect before association and again after success. Once `joinedSession` is true, `connect()` refuses another connection; the retry endpoint refuses it too. The update loop handles an initial connection timeout but has no later-disconnect retry path. The setup AP normally closes 15 seconds after joining. `RETRY_MS` exists but does not implement recovery.

**Consequence:** a router restart or dropped association can leave touch working while phone control stays unavailable until a power cycle. This behavior is also present in stable. It may reflect the earlier deliberate one-attempt policy, but it is expensive in customer support.

**Action:** add bounded station-only reconnection with backoff after a previously successful session. Preserve the decision not to automatically reopen the setup AP. Avoid credential writes on each reconnect; restore mDNS after a successful rejoin and coordinate with updates/queued replies. Retain the pinned-core event locking and tested radio power setting.

**Acceptance:** router outage/recovery, DHCP address change, repeated disconnects and prolonged unavailable Wi-Fi on both targets; touch/rendering remain responsive and saved data unchanged. Native connection tests currently cover helper functions, not this full driver lifecycle.

### 3. Make firmware compatibility explicit before erasing an OTA slot

`OnlineWeb.h` compares only tag equality: a different signed tag becomes `ONLINE_READY`. An additional local probe of the actual handlers confirmed that signed-metadata simulation for older `v0.2.0` is offered as ready by beta 3. This does not bypass signatures; it demonstrates missing version policy.

More immediately, beta 3 reads a chip-bound voltage correction that beta-2-based stable 0.3.0 does not. The documented corrected C3 must stay on calibration-aware firmware, yet the default Release channel can offer stable 0.3.0. Ordinary semantic version ordering alone will not fix this: stable 0.3.0 sorts after beta 3 while lacking that capability. Offline signatures bind board/size/hash but contain no signed version or compatibility capabilities.

**Action:** introduce signed compatibility metadata and a device-side minimum-capability check, including calibration support and storage schema. Separate an intentional return-to-release/downgrade flow from a normal upgrade. Apply the same policy to offline packages and USB recovery. Preserve existing signature verification and reject incompatible images before flash preparation.

**Acceptance:** calibrated versus ordinary C3, S3, equal/older/newer releases, beta-to-stable transitions and incompatible backup/storage versions. Do not rely on rollback as the compatibility guard.

### 4. Separate new-image validation from ordinary degraded operation

`DragonPrototype.ino:620–629` initializes `firmwareValidated=false` every boot. Validation requires working storage/network state and at least 400 mA. After 60 seconds it calls `esp_ota_mark_app_invalid_rollback_and_reboot()` whenever validation has not succeeded, without first restricting that decision to a pending new image.

Thus the intended 300 mA touch-only fallback also reaches the rollback call on an ordinary boot. A storage problem can do likewise. The installed SDK header documents that this API returns an error if no alternative bootable image exists; its return value is ignored here, allowing repeated attempts each loop. The exact physical outcome depends on the partition states and available fallback; it was not exercised in this review.

**Action:** explicitly model first migration, pending-update verification, already-VALID boot and degraded operation. Only reject a new trial image through the update-validation path. If rollback is unavailable, enter a stable diagnostic state and record the reason once. Include rotation-store readiness in the health-policy review too.

**Acceptance:** actual bootloader tests with VALID versus PENDING_VERIFY images, populated versus empty alternate slots, 300 mA fallback and storage-open failure. The native suites exclude this `#ifdef ARDUINO` branch; their pass does not validate it.

### 5. Have one production flashing contract

The recovery path checks an expected firmware tag and requires validation. The older batch flasher calls `check_startup(port, emit)` without those requirements and publishes cache metadata without `firmware_tag`. Its verifier can accept legacy output lacking version/validation fields. Current firmware does emit validation fields and those affect the check, but the requirement itself is optional in this path. `StartupEvidence` also permits a zero ceiling for bare-board use, which should not mean a finished lamp passed functional acceptance.

**Action:** retain a developer bare-board mode, but make production require an immutable release bundle, expected board/tag, valid application state and a usable startup ceiling. Add a local shipping ledger containing unit identifier, release/hash, calibration presence, test date and functional results. Keep device identifiers and captures in ignored local output. Display the selected production release clearly; do not make a development build the accidental shipping default.

**Acceptance:** wrong version, missing fields, rollback to an older version and zero-budget assembled lamp cannot receive a production pass. A flash/startup pass remains separate from LED, touch, LDR and external-power acceptance.

### 6. Provide recovery from a damaged restore journal

`BackupWeb.h::recoverRestore()` returns false for an invalid `pending` record and retains it. `setup()` then returns before normal initialization/network startup. A probe confirmed that an invalid journal remains present after recovery fails. Rebooting alone cannot repair permanently invalid bytes. Reflashing while preserving NVS also preserves this condition.

**Action:** preserve automatic retry for a valid interrupted restore, but add an explicit service recovery path for a corrupt journal. Preserve/export evidence before clearing it. Do not silently discard a valid partially applied restore: cross-namespace consistency needs a defined outcome. Exercise partial writes and exhausted NVS space, not just a fake storage failure before all writes.

### 7. Make clean builds/tests reproducible

`test_release_tools.py` imports `sign_update` and `cryptography` unconditionally. The checked-in CI workflow installs Tk/Xvfb but does not install the Python cryptography dependency. Local tests pass because the bundled runtime already contains it; that is not a declared clean-environment dependency. No remote CI failure is claimed here.

**Action:** maintain a pinned development/test dependency file and install it explicitly in CI. Keep separate dependencies for optional document/CAD tools. Add a clean-environment run and generated-source consistency check. Bring release packaging scripts out of ignored one-off working directories into a supported tool that accepts external key paths and records commit, toolchain, board, tag, schema and hashes. Never commit the private signing key.

## Efficiency improvements worth doing

**Offline updates:** the documented 1,411,440-byte C3 beta 3 image requires 2,757 sequential 512-byte chunk requests, plus start/finish/status. Hex doubles image payload size. At an illustrative 100 ms per exchange, chunk round trips alone take about 4.6 minutes; this is a calculation, not a measured device result. A lost response aborts the whole upload, and the parent session has a fixed 15-minute lifetime. First add acknowledged-offset retry with duplicate-chunk verification and a clear cancel/retry UI. Then benchmark larger bounded chunks or a separately designed bounded binary protocol. Do not merely raise parser limits or weaken update ownership/signatures.

**Page transfer:** the actual embedded UTF-8 page is 49,108 bytes. Python gzip reduces it to 15,289 bytes, about 69% smaller. `BoundedWebServer` currently assembles the response in a heap String; gzip or bounded streaming could reduce initial transfer and temporary memory use, especially on C3. Benchmark page load and minimum free/largest contiguous heap while HTTPS is active. Preserve response deadlines and the offline single-page experience.

**Polling:** the page requests state and alarm roughly every three seconds, adding update status when parents are unlocked. That is approximately 40 or 60 requests/minute per open tab, excluding request time. Pause polling for hidden pages, refresh on return and back off after failures. Consider combining small status responses. Keep editor drafts intact. Do not add WebSockets or a cloud service just to remove a few local requests.

**Rendering:** frame output is capped at roughly 30 Hz, and ambient sampling is already only 4 Hz. These are sensible. Smaller opportunities include calculating preset phase once per frame, caching static mapping/colours, skipping unchanged LED transmissions and checking daily alarm scheduling at clock-second granularity while keeping its active ramp smooth. Profile loop time first; preserve exact current-limiting output and touch latency. No speedup is claimed without measurement.

**Writes:** ordinary play/brightness controls already avoid saving every interaction, and page-open clock sync uses RAM. Preserve that. Consider avoiding whole-library writes when a user reselects the already-active profile or saves unchanged settings, while retaining generation conflict handling.

## Customer experience and support

1. Add a parent-only “Copy support details” action: firmware/board, reset reason, uptime, OTA state, startup result/estimated ceiling, calibration-present flag, Wi-Fi connection/disconnect reason and memory metrics. Omit SSIDs, passwords, tokens and child-created names by default. This can resolve many cases without opening the enclosure.
2. Keep the previously discovered home address durable across browser sessions and make “open in normal browser/bookmark” clear during captive-portal handover. Current address storage is sessionStorage. Test actual iOS/Android behavior before promising automatic handover.
3. Preserve unsaved editor work through accidental refresh or a 409 conflict using a bounded local draft with explicit restore/discard. Re-fetch the current generation and reconcile before saving; never silently overwrite another tab's changes.
4. Label saved profile brightness as startup/default glow, distinct from the temporary play brightness. Explain what is restored after power loss. This avoids “my brightness did not save” reports without adding continuous NVS writes.
5. State alarm readiness and clock limitations plainly. No battery-backed clock means an offline power cycle requires phone synchronization. Timezone rules also have a finite validity window. A new hardware clock is not proposed.

## Suggested delivery order

**First:** correct the shipping guide/QR content, identify the release mix being dispatched, protect calibrated units from incompatible updates and strengthen production release selection. These directly reduce avoidable support incidents.

**Next firmware:** address reconnection and boot validation, then damaged-journal recovery and support diagnostics. Keep each behavioral fix small with focused regression coverage.

**Then:** harden offline upload retry and measure compressed page delivery/polling. Make modest UX improvements before adding new modes, accounts or integrations. Existing hardware already supports the proposed work.

For each supported board/release, record a short repeatable physical acceptance run: cold boot on the intended external supply, touch gestures/LDR, real phone setup and home handover, router outage/rejoin, profile/creation persistence, complete OTA and rollback, restore interruption/recovery, and a sustained overnight run. Laptop USB and external/main power must never be connected simultaneously. These are tests of the fixed product, not a request to redesign it.

## Evidence from this review

- 51 Python tests passed using the bundled Python runtime.
- All 16 native C++ suites passed using the local Zig compiler.
- Existing Playwright phone-sized simulation passed in headless Edge. It is not a physical phone or radio test.
- Additional actual-handler simulations reproduced acceptance of an older signed-tag fixture and retention/rejection of a corrupt restore journal. Crypto, transport and storage remain simulated in these probes.
- Measured embedded page/gzip sizes above. Probe source is retained in ignored `dragon-firmware/.tools/shipping-audit/probe.py`.
- No fresh ESP32 builds, hosted-release checks, actual OTA/rollback, external-power measurements or physical device tests were performed. Existing build and physical records retain their original scope.

Passing tests establish a useful baseline, but do not cover the full Wi-Fi lifecycle, Arduino-only boot-validation logic or real mobile captive portals. Those gaps explain why the findings can coexist with a green suite.
