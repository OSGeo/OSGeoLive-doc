

#---------------------------------------------
# Adding the documentation subdirectories & files
#---------------------------------------------

foreach (dir "osgeolive" ${OSGeoLiveDoc_PROJECTS_NAMES})
    if (EXISTS "${CMAKE_CURRENT_SOURCE_DIR}/${dir}")
        file(COPY "${dir}" DESTINATION "${CMAKE_CURRENT_BINARY_DIR}")
        file(COPY "${dir}" DESTINATION
          "${CMAKE_BINARY_DIR}/presentation/revealjs/images/projects")
        if (OSGeoLiveDoc_DEBUG)
            message(STATUS "   Adding images directory ${dir}")
        endif()
    else()
        if (OSGeoLiveDoc_DEBUG)
            message(STATUS "   Skipping missing images directory ${dir}")
        endif()
    endif()
endforeach()
