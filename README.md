# HomeKit Thread Pairing Fix

A small Home Assistant integration that makes **HomeKit accessories over Thread** pair with the built-in **HomeKit Device** integration again.

## The problem

Pairing a HomeKit-over-Thread accessory (for example Airversa AP2, Nanoleaf Essentials, Onvis, Smartwings) fails like this:

1. You enter the HomeKit code and pairing appears to start.
2. The flow aborts and the log shows `Pairing attempt failed with an unhandled exception`, with `Transaction 0 failed with error 6 (Invalid request` and a traceback that ends in `aiocoap.error.LibraryShutdown`.
3. Every retry says **"This accessory is already paired with another device"**, even after a reset.

Related reports: [home-assistant/core#176816](https://github.com/home-assistant/core/issues/176816), [home-assistant/core#182679](https://github.com/home-assistant/core/issues/182679).

## Why it happens

The pairing itself succeeds. Right after pair setup, the accessory announces itself again over mDNS because its status flag changes from "unpaired" to "paired". The pairing object that was just created has no stored description yet, so aiohomekit treats this announcement as a rediscovery and shuts down the CoAP session. At that moment Home Assistant is still reading the accessory database over that session, so the read fails with `LibraryShutdown` and the config flow aborts. The accessory, however, has already stored the pairing, which is why every later attempt reports "already paired".

## What this integration does

It changes one method of aiohomekit at runtime: the CoAP session is only rebuilt if the address it is using is no longer announced by the accessory or the port has changed. Real address changes are still handled as before. Nothing else is modified.

The same fix is proposed upstream in [Jc2k/aiohomekit#618](https://github.com/Jc2k/aiohomekit/pull/618). Once it is part of a Home Assistant release, you can remove this integration.

## Installation

### HACS

1. HACS → ⋮ → **Custom repositories** → add `https://github.com/Gintokii13/ha-homekit-thread-fix` as type **Integration**.
2. Install **HomeKit Thread Pairing Fix** and restart Home Assistant.
3. **Settings → Devices & services → Add integration → HomeKit Thread Pairing Fix**.

### Manual

Copy `custom_components/homekit_thread_fix` into your `config/custom_components` folder, restart Home Assistant and add the integration as in step 3.

## Pairing afterwards

1. If the accessory now says "already paired", factory-reset it so that it is unpaired again.
2. Make sure it is reachable over Thread from Home Assistant. One common way is to add it to Apple Home once, wait until it uses Thread, and then remove it from Apple Home **without** resetting it.
3. Add it via **HomeKit Device** and enter the HomeKit code.

With debug logging for `custom_components.homekit_thread_fix` turned on, you will see `endpoint unchanged (...); keeping CoAP session` at the moment the fix takes effect.

## Removing

Delete the integration entry under **Settings → Devices & services**. This restores aiohomekit's original behaviour straight away. Then uninstall it in HACS.

## Compatibility

Tested with Home Assistant 2026.11 (aiohomekit 4.0.1). If aiohomekit changes the patched method, the integration logs an error and does nothing.

## License

MIT
