find_package(Qt6 COMPONENTS Widgets REQUIRED)

target_link_libraries(${bin} Qt6::Widgets)

set(${bin}_pkg_config_requires ${${bin}_pkg_config_requires} Qt6Widgets)
