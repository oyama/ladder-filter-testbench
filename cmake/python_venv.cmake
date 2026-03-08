find_package(Python3 REQUIRED COMPONENTS Interpreter)

set(VENV_DIR "${CMAKE_BINARY_DIR}/.venv")
set(VENV_STAMP "${VENV_DIR}/.ready")

if(WIN32)
    set(VENV_PYTHON "${VENV_DIR}/Scripts/python.exe")
else()
    set(VENV_PYTHON "${VENV_DIR}/bin/python")
endif()

add_custom_command(
    OUTPUT "${VENV_STAMP}"
    DEPENDS "${CMAKE_SOURCE_DIR}/pyproject.toml"
    COMMAND "${Python3_EXECUTABLE}" -m venv "${VENV_DIR}"
    COMMAND "${VENV_PYTHON}" -m pip install --upgrade pip
    COMMAND "${VENV_PYTHON}" -m pip install -e "${CMAKE_SOURCE_DIR}"
    COMMAND "${CMAKE_COMMAND}" -E touch "${VENV_STAMP}"
    WORKING_DIRECTORY "${CMAKE_SOURCE_DIR}"
    COMMENT "Setting up Python virtual environment"
)

add_custom_target(python_venv ALL
    DEPENDS "${VENV_STAMP}"
)
