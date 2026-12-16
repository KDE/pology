set(sieves
    fix_kabyle_false_friends.py
    check_kabyle_spell.py
)
get_current_source_subdir(srcsubdir)
install(FILES ${sieves} DESTINATION ${DATA_INSTALL_DIR}/${srcsubdir})