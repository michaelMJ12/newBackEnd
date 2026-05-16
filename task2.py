
def _install_vm(vm_name, vms_dir, downloaded_file_name, os_type, original_vm_name="Ubuntu"):
    try:
        print(f"[DEBUG] Installing VM: {vm_name} in {vms_dir}")
        os.makedirs(vms_dir, exist_ok=True)

        def __download_and_unzip_vm():
            logger.info("Downloading the virtual machine image...")
            downloaded_size = 0

            if os_type == "Ubuntu":
                if platform.system() == 'Darwin':
                    URL = UBUNTU_ARM_URL
                elif platform.machine().lower() in ['amd64', 'x86_64']:
                    URL = UBUNTU_X86_URL
            elif os_type == "Windows":
                if platform.machine().lower() in ['amd64', 'x86_64']:
                    URL = WINDOWS_X86_URL

            hf_endpoint = os.environ.get('HF_ENDPOINT')
            if hf_endpoint and 'hf-mirror.com' in hf_endpoint:
                URL = URL.replace('huggingface.co', 'hf-mirror.com')
                logger.info(f"Using HF mirror: {URL}")

            downloaded_file_name = URL.split('/')[-1]
            while True:
                downloaded_file_path = os.path.join(vms_dir, downloaded_file_name)
                headers = {}
                if os.path.exists(downloaded_file_path):
                    downloaded_size = os.path.getsize(downloaded_file_path)
                    headers["Range"] = f"bytes={downloaded_size}-"

                with requests.get(URL, headers=headers, stream=True) as response:
                    if response.status_code == 416:
                        logger.info("Fully downloaded or the file size changed.")
                        break
                    response.raise_for_status()
                    total_size = int(response.headers.get('content-length', 0))
                    with open(downloaded_file_path, "ab") as file, tqdm(
                        desc="Progress",
                        total=total_size,
                        unit='iB',
                        unit_scale=True,
                        unit_divisor=1024,
                        initial=downloaded_size,
                        ascii=True
                    ) as progress_bar:
                        try:
                            for data in response.iter_content(chunk_size=1024):
                                size = file.write(data)
                                progress_bar.update(size)
                        except (requests.exceptions.RequestException, IOError) as e:
                            print(f"[ERROR] Exception occurred during download: {e}")
                            sleep(RETRY_INTERVAL)
                            logger.error("Retrying...")
                        else:
                            logger.info("Download succeeds.")
                            break

            logger.info("Unzipping the downloaded file...")
            with zipfile.ZipFile(downloaded_file_path, 'r') as zip_ref:
                zip_ref.extractall(os.path.join(vms_dir, vm_name))
            logger.info("Files extracted to: " + str(os.path.join(vms_dir, vm_name)))

        vm_path = os.path.join(vms_dir, vm_name, vm_name + ".vmx")
        if not os.path.exists(vm_path):
            __download_and_unzip_vm()
            _update_vm(os.path.join(vms_dir, vm_name, original_vm_name + ".vmx"), vm_name)
        else:
            logger.info(f"Virtual machine exists: {vm_path}")

        def start_vm(vm_path, max_retries=20):
            print(f"[DEBUG] About to start VM: {vm_path}")
            command = [vmrun_exe, '-T', 'ws', 'start', vm_path, 'nogui']
            for attempt in range(max_retries):
                result = subprocess.run(command, text=True, capture_output=True, encoding="utf-8")
                if result.returncode == 0:
                    logger.info("Virtual machine started.")
                    return True
                else:
                    logger.error(f"Attempt {attempt + 1} failed: {result.stderr}")
                    sleep(RETRY_INTERVAL)
            return False

        if not start_vm(vm_path):
            raise ValueError("Error encountered during VM start, please rerun the code for retrying.")

        def get_vm_ip(vm_path, max_retries=20):
            command = [vmrun_exe, '-T', 'ws', 'getGuestIPAddress', vm_path, '-wait']
            for attempt in range(max_retries):
                result = subprocess.run(command, text=True, capture_output=True, encoding="utf-8")
                if result.returncode == 0:
                    return result.stdout.strip()
                else:
                    logger.error(f"Attempt {attempt + 1} failed: {result.stderr}")
                    sleep(RETRY_INTERVAL)
            return None

        vm_ip = get_vm_ip(vm_path)
        if not vm_ip:
            raise ValueError("Error encountered during IP fetch, please rerun the code.")

        def download_screenshot(ip):
            url = f"http://{ip}:5000/screenshot"
            try:
                response = requests.get(url, timeout=(10, 10))
                if response.status_code == 200:
                    return True
            except Exception as e:
                print(f"[ERROR] Exception during screenshot check: {e}")
                sleep(RETRY_INTERVAL)
            return False

        while not download_screenshot(vm_ip):
            vm_ip = get_vm_ip(vm_path)
            logger.info("Check whether the virtual machine is ready...")

        logger.info("Virtual machine ready. Creating snapshot...")

        def create_vm_snapshot(vm_path, max_retries=20):
            command = [vmrun_exe, '-T', 'ws', 'snapshot', vm_path, 'init_state']
            for attempt in range(max_retries):
                result = subprocess.run(command, text=True, capture_output=True, encoding="utf-8")
                if result.returncode == 0:
                    logger.info("Snapshot created.")
                    return True
                else:
                    logger.error(f"Attempt {attempt + 1} failed: {result.stderr}")
                    sleep(RETRY_INTERVAL)
            return False

        if create_vm_snapshot(vm_path, max_retries=MAX_RETRY_TIMES):
            return vm_path
        else:
            raise ValueError("Error encountered during snapshot creation, please rerun the code.")

    except Exception as e:
        print(f"[ERROR] Exception occurred in _install_vm: {e}")
        raise