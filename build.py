import argparse
import configparser
import os

from build_tools import BUILD_FOLDER, CONAN_HOME_ENV, CONAN_PROFILES_PATH, WORKSPACE_DIR, delete_folder, ensure_toolchain 
from build_tools import execute_command, get_toolchain_file, is_windows, vstudio_data

SCRIPT_FILE_DIR = os.path.realpath(os.path.dirname(__file__)).replace('\\', '/')

def create_profiles():
    execute_command(['conan', 'profile', 'detect', '--force'])
    config = configparser.ConfigParser()
    config.read(f'{CONAN_PROFILES_PATH}/default')
    if not config.has_section("settings"): config.add_section("settings")
    config.set("settings", "arch", "x86_64")
    config.set("settings", "build_type", "Release")
    if is_windows(): 
        config.set("settings", "compiler", "msvc")
        config.set("settings", "compiler.version", vstudio_details().version)
        config.set("settings", "compiler.runtime", "static")
        config.set("settings", "compiler.runtime_type", "Release")
    config.set("settings", "compiler.cppstd", "20")

    with open(f'{CONAN_PROFILES_PATH}/release', "w") as file:
        config.write(file)

    config.set("settings", "build_type", "Debug")
    if is_windows(): 
        config.set("settings", "compiler.runtime_type", "Debug")
    with open(f'{CONAN_PROFILES_PATH}/debug', "w", encoding="UTF-8") as file:
        config.write(file)

def install_dependencies(mode: str):
    execute_command([
        'conan', 'install', '.', 
        f'--output-folder={CONAN_HOME_ENV}/build-{mode}',
        f'--build=missing',
        f'--profile={mode}',
        f'-c tools.cmake.cmaketoolchain:generator=Ninja'
    ])
    os.remove(f'{SCRIPT_FILE_DIR}/CMakeUserPresets.json')

def cmake_config(mode: str):
    os.makedirs(BUILD_FOLDER, exist_ok=True)
    env: dict[str, str] = {} if not is_windows() else vstudio_data().varsall_env
    execute_command([f'cmake', f'-S {SCRIPT_FILE_DIR}', f'-B {BUILD_FOLDER}', 
        f'-DCMAKE_TOOLCHAIN_FILE={get_toolchain_file(mode)}', 
        f'-DCMAKE_BUILD_TYPE={mode.capitalize()}',
        f'-G Ninja'
    ], env=env)

def cmake_build(mode: str):
    os.makedirs(BUILD_FOLDER, exist_ok=True)
    env: dict[str, str] = {} if not is_windows() else vstudio_data().varsall_env
    execute_command(f'cmake --build . --config {mode.capitalize()}', cwd=BUILD_FOLDER, env=env)

def main():
    parser = argparse.ArgumentParser(description="CPP Project")
    parser.add_argument('-c', '--config', default=False, action='store_true', help="Build cmake config.")
    parser.add_argument('-b', '--build', default=False, action='store_true', help="CMake build.")
    parser.add_argument('-r', '--rebuild', default=False, action='store_true', help="CMake delete cache and rebuild.")
    parser.add_argument('-m', '--mode', default="debug", help="Build mode. [debug, release, ...]")
    parser.add_argument('-d', '--dependencies', default=False, action='store_true', help="Download dependencies")
    parser.add_argument('--delete-workspace', default=False, action='store_true', help="Delete workspace")
    args = parser.parse_args()
    ensure_toolchain()

    if args.delete_workspace:
        delete_folder(WORKSPACE_DIR)
    if args.dependencies:
        create_profiles()
        install_dependencies(args.mode)
    if args.rebuild:
        delete_folder(BUILD_FOLDER)
    if args.config or args.rebuild:
        cmake_config(args.mode)
    if args.build or args.rebuild:
        cmake_build(args.mode)

if __name__ == "__main__":
    main()
