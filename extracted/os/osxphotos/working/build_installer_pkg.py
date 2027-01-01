"""Build macOS installer package for osxphotos"""

import macos_pkg_builder

pkg_obj = macos_pkg_builder.Packages(
    pkg_output="dist/osxphotos_installer.pkg",
    pkg_bundle_id="com.rhettbull.osxphotos",
    pkg_version="0.67.1",
    # pkg_preinstall_script="Samples/MyApp/MyPreinstall.sh",
    # pkg_postinstall_script="Samples/MyApp/MyPostinstall.sh",
    pkg_file_structure={
        "build/bin/osxphotos": "/usr/local/bin/osxphotos",
    },
)

pkg_obj.build()
