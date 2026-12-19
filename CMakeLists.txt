cmake_minimum_required(VERSION 3.28)
project(cpp_template LANGUAGES CXX)
set(CMAKE_CXX_STANDARD 20)

find_package(fmt REQUIRED)
find_package(tomlplusplus REQUIRED)
find_package(httplib REQUIRED)

add_executable(${PROJECT_NAME}
    src/main.cpp
)

target_link_libraries(${PROJECT_NAME} PUBLIC
    fmt::fmt
    tomlplusplus::tomlplusplus
    httplib::httplib
)

