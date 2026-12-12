add_library(vector_lib STATIC Vector.cpp)
target_include_directories(vector_lib PUBLIC ${CMAKE_CURRENT_SOURCE_DIR})

add_executable(vector_app main.cpp)
target_link_libraries(vector_app PRIVATE vector_lib)

add_executable(vector_tests VectorTests.cpp)
target_link_libraries(vector_tests PRIVATE vector_lib Catch2::Catch2WithMain)

add_test(NAME vector_tests COMMAND vector_tests)