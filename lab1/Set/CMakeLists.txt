add_library(set_lib STATIC Set.cpp)
target_include_directories(set_lib PUBLIC ${CMAKE_CURRENT_SOURCE_DIR})

add_executable(set_app main.cpp)
target_link_libraries(set_app PRIVATE set_lib)

add_executable(set_tests SetTests.cpp)
target_link_libraries(set_tests PRIVATE set_lib Catch2::Catch2WithMain)

add_test(NAME set_tests COMMAND set_tests)