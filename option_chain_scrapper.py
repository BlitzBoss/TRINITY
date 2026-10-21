from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select
from selenium.webdriver.edge.service import Service
from selenium.webdriver.edge.options import Options

import pyautogui
import time
import os
import ctypes


# ============================================================
# ENSURE CAPS LOCK IS OFF
# ============================================================
def ensure_caps_lock_off():

    # Check current Caps Lock state
    caps_lock_on = ctypes.windll.user32.GetKeyState(0x14) & 1

    if caps_lock_on:

        print("Caps Lock is ON. Turning it OFF...")

        pyautogui.press("capslock")

        time.sleep(0.5)

        # Check again
        caps_lock_on = ctypes.windll.user32.GetKeyState(0x14) & 1

        if caps_lock_on:
            print("Warning: Caps Lock may still be ON. Continuing anyway.")
        else:
            print("✓ Caps Lock is OFF.")

    else:

        print("✓ Caps Lock is already OFF.")

        
# ============================================================
# RUN CAPS LOCK CHECK BEFORE ANYTHING ELSE
# ============================================================

ensure_caps_lock_off()



# ============================================================
# CONFIGURATION
# ============================================================

SAVE_FOLDER = r"D:\BCH\Blitzkrieg Enterprises\r&d\OPTION CHAIN PROJECT\webquerry"

EDGE_BINARY = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"

EDGE_DRIVER = r"D:\BCH\TRINITY\drivers\msedgedriver.exe"

os.makedirs(SAVE_FOLDER, exist_ok=True)


# ============================================================
# GET COMPLETE SAVE STATE
# ============================================================

def get_save_state(filepath):
    """
    Returns the total size and file count of the HTML file
    and its associated '_files' directory.

    Edge's 'Webpage, Complete' save can continue writing
    resources after the main HTML file reaches its final size.
    """

    total_size = 0
    file_count = 0
    latest_mtime = 0

    # Main HTML file
    if os.path.exists(filepath):

        try:
            stat = os.stat(filepath)

            total_size += stat.st_size
            file_count += 1
            latest_mtime = max(latest_mtime, stat.st_mtime)

        except (PermissionError, OSError):
            return None


    # --------------------------------------------------------
    # Companion resource directory
    #
    # Example:
    #
    # Option Chain - NSE India1_files
    # --------------------------------------------------------

    base_name = os.path.splitext(os.path.basename(filepath))[0]

    resource_folder = os.path.join(
        os.path.dirname(filepath),
        base_name + "_files"
    )

    if os.path.isdir(resource_folder):

        for root, dirs, files in os.walk(resource_folder):

            for name in files:

                full_path = os.path.join(root, name)

                try:

                    stat = os.stat(full_path)

                    total_size += stat.st_size
                    file_count += 1
                    latest_mtime = max(
                        latest_mtime,
                        stat.st_mtime
                    )

                except (PermissionError, OSError):
                    return None

    return total_size, file_count, latest_mtime


# ============================================================
# WAIT UNTIL EDGE HAS COMPLETELY FINISHED SAVING
# ============================================================

def wait_for_download(filepath, timeout=180):

    start = time.time()

    previous_state = None

    stable_since = None

    print("Waiting for Edge to completely finish saving...")

    while time.time() - start < timeout:

        state = get_save_state(filepath)

        if state is not None:

            total_size, file_count, latest_mtime = state

            print(
                f"Save state: "
                f"{total_size} bytes | "
                f"{file_count} files"
            )

            # ------------------------------------------------
            # Detect unchanged complete save state
            # ------------------------------------------------

            if (
                total_size > 0
                and file_count > 0
                and state == previous_state
            ):

                if stable_since is None:
                    stable_since = time.time()

                stable_time = time.time() - stable_since

                print(
                    f"Save unchanged for "
                    f"{stable_time:.1f} seconds"
                )

                # ------------------------------------------------
                # Require 10 seconds of complete inactivity
                # ------------------------------------------------

                if stable_time >= 10:

                    print(
                        "✓ Edge save operation appears complete."
                    )

                    # ------------------------------------------------
                    # Final safety buffer.
                    #
                    # Edge can take a little additional time
                    # after filesystem activity stops.
                    # ------------------------------------------------

                    time.sleep(5)

                    # Re-check once more after the safety buffer

                    final_state = get_save_state(filepath)

                    if final_state == state:

                        print(
                            "✓ Save confirmed complete."
                        )

                        return True

                    # Something changed again.
                    # Reset monitoring.

                    print(
                        "Edge continued writing. "
                        "Continuing to monitor..."
                    )

                    stable_since = None

            else:

                stable_since = None

            previous_state = state

        else:

            stable_since = None

        time.sleep(1)


    return False

# ============================================================
# START TOTAL EXECUTION TIMER
# ============================================================

total_start_time = time.perf_counter()

# ============================================================
# START MICROSOFT EDGE
# ============================================================

edge_options = Options()

edge_options.binary_location = EDGE_BINARY

edge_service = Service(EDGE_DRIVER)

driver = webdriver.Edge(
    service=edge_service,
    options=edge_options
)

driver.maximize_window()

driver.get("https://www.nseindia.com/option-chain")

print("Waiting for NSE to load...")

time.sleep(10)


# ============================================================
# GET FIRST THREE EXPIRIES
# ============================================================

dropdown = Select(
    driver.find_element(By.ID, "expirySelect")
)

expiries = [
    x.get_attribute("value")
    for x in dropdown.options[1:4]
]

print("\nFound expiries:")

for expiry in expiries:
    print(expiry)


# ============================================================
# PROCESS EACH EXPIRY
# ============================================================

for i, expiry in enumerate(expiries, start=1):

    print("\n" + "=" * 50)

    print(f"Processing: {expiry}")


    # --------------------------------------------------------
    # SELECT EXPIRY
    # --------------------------------------------------------

    dropdown = Select(
        driver.find_element(By.ID, "expirySelect")
    )

    dropdown.select_by_visible_text(expiry)

    print("Waiting for option chain refresh...")

    time.sleep(5)


    # --------------------------------------------------------
    # FILE NAME
    # --------------------------------------------------------

    filename = os.path.join(
        SAVE_FOLDER,
        f"Option Chain - NSE India{i}.html"
    )


    # --------------------------------------------------------
    # DELETE EXISTING FILE
    # --------------------------------------------------------

    if os.path.exists(filename):

        print("Deleting old file...")

        try:

            os.remove(filename)

        except PermissionError:

            print(
                "File is in use. Close Excel or Edge."
            )

            driver.quit()

            raise


    # --------------------------------------------------------
    # DELETE OLD RESOURCE DIRECTORY
    #
    # Edge's 'Webpage, Complete' save creates:
    #
    # Option Chain - NSE India1_files
    #
    # Remove stale directory before starting a new save.
    # --------------------------------------------------------

    resource_folder = os.path.join(
        SAVE_FOLDER,
        f"Option Chain - NSE India{i}_files"
    )

    if os.path.isdir(resource_folder):

        print("Deleting old resource folder...")

        try:

            import shutil

            shutil.rmtree(resource_folder)

        except PermissionError:

            print(
                "Resource folder is in use. "
                "Close Excel or Edge."
            )

            driver.quit()

            raise


    # --------------------------------------------------------
    # SAVE PAGE
    # --------------------------------------------------------

    print(f"Saving: {filename}")

    pyautogui.hotkey("ctrl", "s")

    time.sleep(3)

    pyautogui.write(filename)

    time.sleep(1)

    pyautogui.press("enter")


    # --------------------------------------------------------
    # Give Edge time to begin the save operation
    # --------------------------------------------------------

    time.sleep(1)


    # --------------------------------------------------------
    # WAIT FOR COMPLETE SAVE
    # --------------------------------------------------------

    print(
        "Waiting for Edge to completely finish saving..."
    )

    if wait_for_download(filename):

        print(
            f"✓ Saved successfully: {filename}"
        )

    else:

        print(
            f"✗ Save timeout: {filename}"
        )

        driver.quit()

        raise Exception(
            "Edge save operation did not complete."
        )


    # --------------------------------------------------------
    # FINAL BUFFER BEFORE NEXT QUERY
    # --------------------------------------------------------

    print(
        "Previous save fully confirmed. "
        "Preparing next expiry..."
    )

    #time.sleep(3)


# ============================================================
# EXIT
# ============================================================

print("\nAll files downloaded successfully.")


# ============================================================
# EXIT
# ============================================================

total_elapsed = time.perf_counter() - total_start_time

print("\nAll files downloaded successfully.")

print(
    f"Total execution time: "
    f"{total_elapsed:.2f} seconds "
    f"({total_elapsed / 60:.2f} minutes)"
)

driver.quit()