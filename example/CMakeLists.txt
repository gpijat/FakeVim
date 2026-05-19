cmake_minimum_required(VERSION 3.16)
project(fakevim_example)

find_package(fakevim REQUIRED)
find_package(Qt6 COMPONENTS Widgets REQUIRED)

set(bin fakevim_example)
add_executable(${bin} main.cpp editor.cpp)

set(CMAKE_INCLUDE_CURRENT_DIR ON)
qt_generate_moc("editor.cpp" "editor.moc")
target_sources(${bin} PRIVATE "editor.moc")

target_link_libraries(${bin} fakevim)
target_link_libraries(${bin} Qt6::Widgets)
