set(files
    common-mistakes.rules
    annex-state.rules
    orthography.rules
    typography.rules
    terminology.rules
    rules.info
)
get_current_source_subdir(srcsubdir)
install(FILES ${files} DESTINATION ${DATA_INSTALL_DIR}/${srcsubdir})