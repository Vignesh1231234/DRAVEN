cmake_minimum_required(VERSION 3.20)
project(draven_inference LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
option(DRAVEN_WITH_LLAMA "Enable llama.cpp token generation backend" OFF)

add_library(draven_core
    src/tensor.cpp
    src/kv_cache.cpp
    src/engine.cpp
)
target_include_directories(draven_core PUBLIC include)

add_executable(draven_cpp src/main.cpp)
target_link_libraries(draven_cpp PRIVATE draven_core)

if(DRAVEN_WITH_LLAMA)
    if(NOT DEFINED LLAMA_CPP_DIR)
        message(FATAL_ERROR "Set LLAMA_CPP_DIR to a llama.cpp checkout.")
    endif()
    add_subdirectory(${LLAMA_CPP_DIR} ${CMAKE_BINARY_DIR}/llama.cpp)
    target_link_libraries(draven_core PUBLIC llama)
    target_compile_definitions(draven_core PUBLIC DRAVEN_WITH_LLAMA)
endif()

enable_testing()
add_test(NAME core_selfcheck COMMAND draven_cpp)
