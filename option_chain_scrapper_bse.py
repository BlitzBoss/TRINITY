from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select, WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.edge.service import Service
from selenium.webdriver.edge.options import Options
import pyautogui
import time
import os
import ctypes
import shutil

# ============================================================
# ENSURE CAPS LOCK IS OFF
# ============================================================
def ensure_caps_lock_off():
    caps_lock_on = ctypes.windll.user32.GetKeyState(0x14) & 1
    if caps_lock_on:
        print("Caps Lock is ON. Turning it OFF...")
        pyautogui.press("capslock")
        time.sleep(0.5)
        caps_lock_on = ctypes.windll.user32.GetKeyState(0x14) & 1
        if caps_lock_on:
            print("Warning: Caps Lock may still be ON. Continuing anyway.")
        else:
            print("✓ Caps Lock is OFF.")
    else:
        print("✓ Caps Lock is already OFF.")

ensure_caps_lock_off()

# ============================================================
# CONFIGURATION
# ============================================================
SAVE_FOLDER = r"D:\BCH\Blitzkrieg Enterprises\r&d\OPTION CHAIN PROJECT\BSE"
EDGE_BINARY = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
EDGE_DRIVER = r"D:\BCH\TRINITY\drivers\msedgedriver.exe"
os.makedirs(SAVE_FOLDER, exist_ok=True)

# ============================================================
# GET COMPLETE SAVE STATE
# ============================================================
def get_save_state(filepath):
    total_size = 0
    file_count = 0
    latest_mtime = 0

    if os.path.exists(filepath):
        try:
            stat = os.stat(filepath)
            total_size += stat.st_size
            file_count += 1
            latest_mtime = max(latest_mtime, stat.st_mtime)
        except (PermissionError, OSError):
            return None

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
                    latest_mtime = max(latest_mtime, stat.st_mtime)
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
            print(f"Save state: {total_size} bytes | {file_count} files")
            if (total_size > 0 and file_count > 0 and state == previous_state):
                if stable_since is None:
                    stable_since = time.time()
                stable_time = time.time() - stable_since
                print(f"Save unchanged for {stable_time:.1f} seconds")
                if stable_time >= 10:
                    print("✓ Edge save operation appears complete.")
                    time.sleep(5)
                    final_state = get_save_state(filepath)
                    if final_state == state:
                        print("✓ Save confirmed complete.")
                        return True
                    print("Edge continued writing. Continuing to monitor...")
                    stable_since = None
            else:
                stable_since = None
            previous_state = state
        else:
            stable_since = None
        time.sleep(1)
    return False

# ============================================================
# START TIMER
# ============================================================
total_start_time = time.perf_counter()

# ============================================================
# START MICROSOFT EDGE
# ============================================================
edge_options = Options()
edge_options.binary_location = EDGE_BINARY
edge_service = Service(EDGE_DRIVER)
driver = webdriver.Edge(service=edge_service, options=edge_options)
driver.maximize_window()

driver.get("https://www.bseindia.com/stock-share-price/future-options/derivatives/1")
print("Waiting for BSE to load...")
time.sleep(15)

# ============================================================
# WAIT FOR THE OPTION CHAIN PANE TO RENDER (Angular SPA)
# ============================================================
wait = WebDriverWait(driver, 30)

optionchain_pane = wait.until(
    EC.presence_of_element_located((By.ID, "optionchain"))
)
print("✓ Option Chain pane is present.")

# ------------------------------------------------------------
# XPaths scoped to the Option Chain tab only.
# We identify each <select> by the <strong> label it follows.
# ------------------------------------------------------------
EXPIRY_SELECT_XPATH = (
    ".//div[contains(@class,'label-left-corp-announce')]"
    "[.//strong[contains(.,'Expiry Date')]]"
    "/following-sibling::div//select"
)

STRIKE_SELECT_XPATH = (
    ".//div[contains(@class,'label-left-corp-announce')]"
    "[.//strong[contains(.,'Strike Price')]]"
    "/following-sibling::div//select"
)

# Wait for the expiry select to actually be there
wait.until(
    lambda d: d.find_element(By.ID, "optionchain")
                .find_elements(By.XPATH, EXPIRY_SELECT_XPATH)
)

# ============================================================
# GET FIRST THREE EXPIRIES
# ============================================================
expiry_select_el = optionchain_pane.find_element(By.XPATH, EXPIRY_SELECT_XPATH)
expiry_dropdown = Select(expiry_select_el)

# options[0] is the placeholder "Select" → skip it
expiries = [
    opt.get_attribute("value")
    for opt in expiry_dropdown.options[1:4]
]

print("\nFound expiries:")
for exp in expiries:
    print(exp)

# ============================================================
# PROCESS EACH EXPIRY
# ============================================================
for i, expiry in enumerate(expiries, start=1):
    print("\n" + "=" * 50)
    print(f"Processing: {expiry}")

    # --------------------------------------------------------
    # RE-LOCATE pane + dropdown (Angular re-renders them)
    # --------------------------------------------------------
    optionchain_pane = driver.find_element(By.ID, "optionchain")
    expiry_select_el = optionchain_pane.find_element(By.XPATH, EXPIRY_SELECT_XPATH)
    expiry_dropdown = Select(expiry_select_el)

    # --------------------------------------------------------
    # SELECT EXPIRY
    # --------------------------------------------------------
    expiry_dropdown.select_by_visible_text(expiry)
    print("Waiting for option chain to refresh...")
    time.sleep(6)

    # --------------------------------------------------------
    # FILE NAME
    # --------------------------------------------------------
    filename = os.path.join(
        SAVE_FOLDER,
        f"Option Chain - BSE India{i}.html"
    )

    # --------------------------------------------------------
    # DELETE EXISTING FILE
    # --------------------------------------------------------
    if os.path.exists(filename):
        print("Deleting old file...")
        try:
            os.remove(filename)
        except PermissionError:
            print("File is in use. Close Excel or Edge.")
            driver.quit()
            raise

    # --------------------------------------------------------
    # DELETE OLD RESOURCE DIRECTORY
    # --------------------------------------------------------
    resource_folder = os.path.join(
        SAVE_FOLDER,
        f"Option Chain - BSE India{i}_files"
    )
    if os.path.isdir(resource_folder):
        print("Deleting old resource folder...")
        try:
            shutil.rmtree(resource_folder)
        except PermissionError:
            print("Resource folder is in use. Close Excel or Edge.")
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
    time.sleep(1)

    # --------------------------------------------------------
    # WAIT FOR COMPLETE SAVE
    # --------------------------------------------------------
    print("Waiting for Edge to completely finish saving...")
    if wait_for_download(filename):
        print(f"✓ Saved successfully: {filename}")
    else:
        print(f"✗ Save timeout: {filename}")
        driver.quit()
        raise Exception("Edge save operation did not complete.")

    print("Previous save fully confirmed. Preparing next expiry...")

# ============================================================
# EXIT
# ============================================================
print("\nAll files downloaded successfully.")
total_elapsed = time.perf_counter() - total_start_time
print(
    f"Total execution time: "
    f"{total_elapsed:.2f} seconds "
    f"({total_elapsed / 60:.2f} minutes)"
)
driver.quit()