set(files
    desktop.rules
    filter.include
    format.rules
    hig.rules
    optional.rules
    spelling.rules
    terminology.rules
    typography.rules
)
get_current_source_subdir(srcsubdir)
install(FILES ${files} DESTINATION ${DATA_INSTALL_DIR}/${srcsubdir})
