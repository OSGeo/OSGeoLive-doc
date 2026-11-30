

#---------------------
# Files
#---------------------
set(PROJECT_FILES
    #"disclaimer.rst"
    "osgeo_contact.rst"
    "index.rst"
    "contact.rst"
    "sponsors.rst"
    "welcome_message.txt"
    "copyright.rst"
    "download.rst"
    "sponsors_osgeo.rst"
    "prior_applications.rst"
    )


#---------------------
# Directories
#---------------------
set(PROJECT_SUBDIRS
    "quickstart"
    "overview"
    )


# configured documentation tools and intermediate build results
# SPHINX_BUILD_DIR is set in the top-level CMakeLists.txt (build/_build)
set(DOCUMENTATION_BUILD_DIR "${SPHINX_BUILD_DIR}")
set(DOCUMENTATION_SOURCE_DIR "${CMAKE_CURRENT_BINARY_DIR}")

message(STATUS "DOCUMENTATION_BUILD_DIR = ${DOCUMENTATION_BUILD_DIR}")
message(STATUS "DOCUMENTATION_SOURCE_DIR = ${DOCUMENTATION_SOURCE_DIR}")

file(READ ${CMAKE_SOURCE_DIR}/menuselections.conf PROJECT_menuselections)

#---------------------------------------------
# Adding the documentation subdirectories & files
#---------------------------------------------

foreach (dir ${PROJECT_SUBDIRS})
    if (PROJECT_DEBUG)
        message(STATUS "   Adding directory ${dir}")
    endif()
    add_subdirectory(${dir})
endforeach()

foreach (file ${PROJECT_FILES})
    if (PROJECT_VERBOSE_DEBUG)
        message(STATUS "    Adding file ${file}")
    endif()
    configure_file(${file} ${file})
endforeach()

add_subdirectory(images)

#---------------------------------------------
# Adding the scripts and executing
#---------------------------------------------

add_subdirectory(scripts)
add_custom_command(
    OUTPUT "${CMAKE_CURRENT_BINARY_DIR}/overview/overview.rst"
        "${CMAKE_CURRENT_BINARY_DIR}/metrics.rst"

    COMMAND ${PERL_EXECUTABLE} ${CMAKE_CURRENT_BINARY_DIR}/scripts/build_overview.pl
    COMMAND ${PERL_EXECUTABLE} ${CMAKE_CURRENT_BINARY_DIR}/scripts/build_metrics.pl

    DEPENDS
    ${CMAKE_CURRENT_BINARY_DIR}/scripts/build_overview.pl
    ${CMAKE_CURRENT_BINARY_DIR}/scripts/build_metrics.pl
    ${CMAKE_SOURCE_DIR}/projects_info.csv
    )


#---------------------------------------------
# Adding the sphinx subdirectories and files
#---------------------------------------------
configure_file("conf.py" "conf.py" @ONLY)
add_subdirectory(_themes)

set(SPHINX_DOCUMENTATION_DIR "${CMAKE_CURRENT_BINARY_DIR}")


# Internal variables.
option(LATEX_PAPER_SIZE
    "Set a4|letter (default=letter) paper size" "letter")

option(SPHINX_OPTS
    "Set Sphinx options (default are sphinx defaults)")

message(STATUS "SPHINX_OPTS=${SPHINX_OPTS}")

set(LATEX_PAPER_SIZE " -D latex_paper_size=${LATEX_PAPER_SIZE}")


if (LOCALE)
    add_custom_target(locale
        COMMAND ${SPHINX_EXECUTABLE}

        -b gettext

         # the location of the documentation to be build
        "${DOCUMENTATION_BUILD_DIR}"

         # the location of the pot files
        "${CMAKE_SOURCE_DIR}/locale/pot"

        COMMAND sphinx-intl update -d ${CMAKE_SOURCE_DIR}/locale -l en > locale_changes.txt

        #COMMAND sphinx-intl update-txconfig-resources --locale-dir ${CMAKE_SOURCE_DIR}/locale --pot-dir ${CMAKE_SOURCE_DIR}/locale/pot --transifex-project-name osgeolive


        DEPENDS overview/overview.rst metrics.rst

        COMMENT "Generating POT & PO files ..."
        )
    return()
endif()


add_custom_target(doc
    COMMENT "Building documentation with Sphinx")

foreach (format ${PROJECT_DOC_TARGETS})
    add_custom_target("${format}" ALL
      COMMENT "Building ${format} documentation with Sphinx")

    configure_file("forward.html" "${DOCUMENTATION_BUILD_DIR}/${format}/index.html")

    foreach (lang ${PROJECT_BUILD_LANGUAGES})
      add_custom_target(
        "${format}-${lang}"
        COMMAND ${SPHINX_EXECUTABLE}
        -c ${CMAKE_CURRENT_BINARY_DIR}
        -d ${CMAKE_CURRENT_BINARY_DIR}/doctrees
        -b ${format}
        -D language='${lang}'
        ${sphinx_flags}

        # the location of the documentation to be build
        "${DOCUMENTATION_SOURCE_DIR}"

        # Where the documentations is written
        "${DOCUMENTATION_BUILD_DIR}/${format}/${lang}"

        COMMENT "Generating ${format}/${lang} documentation"
        SOURCES ${PROJECT_DOC_FILES}  ${PROJECT_IMG_FILES}
        DEPENDS ${PROJECT_DOC_FILES}  ${PROJECT_IMG_FILES}
        DEPENDS overview/overview.rst metrics.rst
      )
      add_dependencies(${format} "${format}-${lang}")

    endforeach()
    add_dependencies(doc "${format}")

endforeach()
