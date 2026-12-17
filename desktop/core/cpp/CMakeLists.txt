# Fusion Core — C++ prototípus (B), 0.0.93: a fusiond C++-ban (ugyanaz a D-Bus-szerződés, mint a Python-változaté:
# ../dbus/org.fusionos.Core.xml) és a Fusion.Core QML-modul (kliens: a szolgáltatás tulajdonságai QML-ben, a
# PropertiesChanged jelzésre frissülve). Fordítás: build/fusion-build core (build-chrootban, noble Qt 6.4).
cmake_minimum_required(VERSION 3.16)
project(FusionCore LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_AUTOMOC ON)
if(NOT CMAKE_BUILD_TYPE)
  set(CMAKE_BUILD_TYPE Release)
endif()

find_package(Qt6 6.4 REQUIRED COMPONENTS Core DBus Qml)

# --- a szolgáltatás ---
qt_add_executable(fusiond-cpp fusiond.cpp network.cpp network.h devices.cpp devices.h storage.cpp storage.h graphics.cpp graphics.h process.cpp process.h)
target_link_libraries(fusiond-cpp PRIVATE Qt6::Core Qt6::DBus)
target_compile_definitions(fusiond-cpp PRIVATE FUSION_CORE_XML="/usr/lib/fusion/desktop/core/dbus/org.fusionos.Core.xml"
                                               FUSION_CORE_XML_SRC="${CMAKE_CURRENT_SOURCE_DIR}/../dbus/org.fusionos.Core.xml")

# --- a QML-modul: import Fusion.Core ---
# a bővítmény maga a háttérkönyvtár (PLUGIN_TARGET = a cél): egyetlen .so, nincs külön libfusioncore.so
qt_add_qml_module(fusioncoreplugin
  URI Fusion.Core
  VERSION 1.0
  PLUGIN_TARGET fusioncoreplugin
  OUTPUT_DIRECTORY ${CMAKE_BINARY_DIR}/qml/Fusion/Core
  SOURCES fusioncore.h fusioncore.cpp
)
target_link_libraries(fusioncoreplugin PRIVATE Qt6::Core Qt6::DBus Qt6::Qml)
