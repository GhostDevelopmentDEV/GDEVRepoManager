import os
import requests
from tqdm import tqdm
from pathlib import Path
from time import sleep

# For example how lists works:

# repolist.list:
# "test": 1.2.3, "Description", "Nickname/repository"
# "test2": 1.1.1, "Description2", "Nickname/repository2"

# installedrepo.list
# "test": 1.2.3, "Description", "Nickname/repository"
# "test2": 1.1.1, "Description2", "Nickname/repository2"

USERNAME = "YOURGITHUBUSERNAME"
REPO_LIST_URL = f"https://raw.githubusercontent.com/{USERNAME}/link/to/your/repo/where/is/list_of_repo"
INSTALLED_FILE = "installedrepo.list"

def parse_repo_list(content):
    repos = {}
    for line in content.strip().split('\n'):
        if not line.strip():
            continue
        # Example: "Name": 1.2.3, "Description", "owner/repo"
        try:
            name_part, rest = line.split(":", 1)
            name = name_part.strip().strip('"')
            version, desc_link = rest.split(",", 1)
            version = version.strip()
            desc, link = desc_link.split(",", 1)
            desc = desc.strip().strip('"')
            link = link.strip().strip('"')
            repos[name] = {"version": version, "description": desc, "link": link}
        except ValueError:
            print(f"[!] Error in line: {line}")
    return repos

def load_repo_list():
    try:
        response = requests.get(REPO_LIST_URL)
        response.raise_for_status()
        return parse_repo_list(response.text)
    except Exception as e:
        print(f"[!] Error loading repolist.list: {e}")
        return {}

def ensure_installed_file():
    if not os.path.exists(INSTALLED_FILE):
        with open(INSTALLED_FILE, 'w', encoding='utf-8') as f:
            f.write("")

def load_installed():
    ensure_installed_file()
    installed = {}
    with open(INSTALLED_FILE, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                name_part, rest = line.split(":", 1)
                name = name_part.strip().strip('"')
                version, desc_link = rest.split(",", 1)
                version = version.strip()
                desc, link = desc_link.split(",", 1)
                desc = desc.strip().strip('"')
                link = link.strip().strip('"')
                installed[name] = {"version": version, "description": desc, "link": link}
            except ValueError:
                continue
    return installed

def save_installed(repos):
    with open(INSTALLED_FILE, 'w', encoding='utf-8') as f:
        for name, data in repos.items():
            f.write(f'"{name}": {data["version"]}, "{data["description"]}", "{data["link"]}"\n')

def get_repo_contents(owner, repo, path=""):
    url = f"https://api.github.com/repos/{owner}/{repo}/contents{path}"
    response = requests.get(url)
    response.raise_for_status()
    return response.json()

def download_file(url, dest_path):
    response = requests.get(url, stream=True)
    response.raise_for_status()
    total_size = int(response.headers.get('content-length', 0))

    with open(dest_path, 'wb') as f:
        with tqdm(total=total_size, unit='B', unit_scale=True, desc=f"Downloading {dest_path.name}") as pbar:
            for chunk in response.iter_content(chunk_size=1024):
                f.write(chunk)
                pbar.update(len(chunk))

def download_repo_recursive(owner, repo, path="", local_dir=""):
    contents = get_repo_contents(owner, repo, path)
    for item in contents:
        name = item['name']
        full_path = Path(path) / name
        local_path = Path(local_dir) / full_path

        if item['type'] == 'file':
            local_path.parent.mkdir(parents=True, exist_ok=True)
            download_file(item['download_url'], local_path)
        elif item['type'] == 'dir':
            download_repo_recursive(owner, repo, str(full_path), local_dir)

def menu():
    repos = load_repo_list()
    installed = load_installed()

    while True:
        print("\n--- Menu ---")
        print("1. Download program")
        print("2. Uninstall program")
        print("3. Check for updates")
        print("4. View list of programs")
        print("5. Exit")
        
        choice = input("Select an action: ").strip()

        if choice == "1":
            print("\nAvailable programs:")
            for i, name in enumerate(repos.keys(), start=1):
                print(f"{i}. {name} - {repos[name]['description']}")
            try:
                idx = int(input("Enter program number: ")) - 1
                name = list(repos.keys())[idx]
                full_path = repos[name]["link"]
                if "/" not in full_path:
                    print("❌ Invalid path format in repolist.list")
                    continue
                owner, repo_path = full_path.split("/", 1)
                dest = input("Enter download path (default is current): ").strip()
                if not dest:
                    dest = "."
                dest_dir = os.path.join(dest, repo_path)
                os.makedirs(dest_dir, exist_ok=True)
                print(f"📁 Creating folder: {dest_dir}")
                download_repo_recursive(owner, repo_path, local_dir=dest_dir)
                print(f"✅ {name} downloaded successfully! Program is available in {dest_dir}")
                installed[name] = repos[name]
                save_installed(installed)
                sleep(10)
            except (ValueError, IndexError):
                print("❌ Invalid selection.")

        elif choice == "2":
            if not installed:
                print("❌ No installed programs.")
                continue
            print("\nInstalled programs:")
            for i, name in enumerate(installed.keys(), start=1):
                print(f"{i}. {name}")
            try:
                idx = int(input("Enter program number to uninstall: ")) - 1
                name = list(installed.keys())[idx]
                folder = os.path.join(".", name)
                if os.path.exists(folder):
                    import shutil
                    shutil.rmtree(folder)
                    print(f"🗑️ Program {name} uninstalled.")
                    sleep(10)
                else:
                    print(f"⚠️ Folder {name} not found.")
                del installed[name]
                save_installed(installed)
            except (ValueError, IndexError):
                print("❌ Invalid selection.")

        elif choice == "3":
            print("🔍 Checking for updates...")
            all_repos = load_repo_list()
            for name, data in installed.items():
                if name in all_repos and all_repos[name]["version"] != data["version"]:
                    print(f"🆕 Update available for {name}: {data['version']} → {all_repos[name]['version']}")
                else:
                    print(f"✅ {name} — up to date.")

        elif choice == "4":
            print("\nAvailable programs:")
            for name, data in repos.items():
                status = "installed" if name in installed else "not installed"
                print(f"- {name} ({data['version']}) — {status}")

        elif choice == "5":
            print("👋 Goodbye!")
            sleep(3)
            break
        else:
            print("❌ Invalid selection. Try again.")

if __name__ == "__main__":
    ensure_installed_file()
    menu()
