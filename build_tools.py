import dataclasses
import os
import pickle
import platform
import re
import shutil
import subprocess
import urllib.request

def realpath(path: str) -> str: return re.sub('\\/+', '/', re.sub('\\\\+', '/', os.path.realpath(path)))

_SCRIPT_FILE_DIR = realpath(os.path.dirname(__file__))
WORKSPACE_DIR   = f'{_SCRIPT_FILE_DIR}/.workspace'
CONAN_HOME_ENV  = f'{WORKSPACE_DIR}/.conan'
CONAN_PROFILES_PATH   = f'{CONAN_HOME_ENV}/profiles'
BUILD_FOLDER    = f'{WORKSPACE_DIR}/build/'

_VSWHERE_PATH   = f'{WORKSPACE_DIR}/vswhere/'
_VS_DETAILS_CACHE_PATH = f'{WORKSPACE_DIR}/vs_details.pickle'

def execute_command(command: str | list[str], cwd: str | None = None, return_stdout: bool = False, env: dict[str, str] | None = None) -> str:
    cwd = _SCRIPT_FILE_DIR if cwd is None else cwd
    env =  os.environ.copy() | {} if env is None else env
    env['CONAN_HOME'] = CONAN_HOME_ENV
    print(f"Executing: {command if type(command) == str else ' '.join(command)} | CWD: {cwd}")
    process = subprocess.run(command, env=env, cwd = cwd, shell=type(command) == str, stdout=subprocess.PIPE if return_stdout else None)
    if process.returncode != 0: raise Exception(f"Process ends with error: {process.returncode}")
    if process.stdout is None: return ""
    return process.stdout.decode("utf-8")

def is_linux(): return platform.system() == "Linux"
def is_windows(): return platform.system() == "Windows"
def is_macos(): return platform.system() == "Darwin"

def delete_folder(path: str):
    if not os.path.exists(path): return
    if is_linux() or is_macos(): execute_command(['rm', '-rf' , path])
    else: 
        for c in [f'del /f /s /q "{path}" > nul', f'rmdir /s /q "{path}"']: execute_command(c)

def ensure_toolchain():
    if shutil.which("cmake") is None: raise Exception("[ERROR] No cmake in path. ")
    if shutil.which("ninja") is None: raise Exception("[ERROR] No ninja in path.")
    if (is_linux() or is_macos()) and (shutil.which("g++") is None and shutil.which("clang++") is None):
        print("[WARNING] No gcc nor clang in path. May cause problems with toolchain.")
    if is_windows() and vstudio_data() == None: #Will crash if not detected
        print("[WARNING] No msvc detected. May cause problems with toolchain.")

def get_toolchain_file(mode: str): return f'{CONAN_HOME_ENV}/build-{mode}/build/{mode.capitalize()}/generators/conan_toolchain.cmake'

@dataclasses.dataclass
class VSDetails:
    varsall_env: dict[str, str]
    version: str

def vstudio_data(vcvarsall_arch: str = "x64") -> VSDetails:
    if not is_windows(): raise Exception("Windows specific function run not on windows.")
    if os.path.exists(_VS_DETAILS_CACHE_PATH):
        with open(_VS_DETAILS_CACHE_PATH, 'rb') as file:
            return pickle.load(file)
    def _get_vswhere():
        vswhere_path = os.path.expandvars("%ProgramFiles(x86)%/Microsoft Visual Studio/Installer/vswhere.exe")
        if os.path.exists(vswhere_path): return vswhere_path
        downloaded_exe = f'{_VSWHERE_PATH}/vswhere.exe'
        if os.path.exists(downloaded_exe): return downloaded_exe
        os.makedirs(os.path.dirname(downloaded_exe), exist_ok=True)
        urllib.request.urlretrieve("https://github.com/microsoft/vswhere/releases/download/3.1.7/vswhere.exe", downloaded_exe)
        return downloaded_exe
    vswhere = _get_vswhere()
    process_output = execute_command([vswhere], return_stdout=True)
    if process_output is None or len(process_output) == 0: raise Exception("vswhere detected nothing")
    ide_vers = [int(x.strip()) for x in re.findall("catalog_featureReleaseYear: (.*)", process_output)]
    paths = [x.strip() for x in re.findall("resolvedInstallationPath: (.*)", process_output)]
    if len(ide_vers) == 0 or len(paths) == 0: raise Exception("vswhere variables not found")
    newest_idx = ide_vers.index(max(ide_vers))
    def _get_ver():
        match ide_vers[newest_idx]:
            case 2015: return 191
            case 2017: return 192
            case 2019: return 193
            case 2022: return 194
            case 2026: return 195
        return None
    ver = _get_ver()
    if ver is None: raise Exception(f"not recognized VS version: {ide_vers[newest_idx]}")

    varsall_path = f'{realpath(paths[newest_idx])}/VC/Auxiliary/Build/vcvarsall.bat'
    varsall_output = execute_command(f'"{varsall_path}" {vcvarsall_arch} > nul && SET', return_stdout=True)
    if varsall_output == None or len(varsall_output) == 0:
        raise Exception(f"varsall printed nothing")
    env_lines = varsall_output.splitlines()
    env_dict: dict[str, str] = {}
    for env_line in env_lines:
        eq_index = env_line.find('=')
        env_var_name, env_var_value = env_line[0 : eq_index], env_line[eq_index + 1:]
        env_dict[env_var_name] = env_var_value
    output = VSDetails(env_dict, str(ver))
    with open(_VS_DETAILS_CACHE_PATH, 'wb') as file:
        pickle.dump(output, file, protocol=pickle.HIGHEST_PROTOCOL)
    return output