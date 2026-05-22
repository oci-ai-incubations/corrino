# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
import os
import sys

if __name__ == "__main__":
    template_filepath = sys.argv[1]

    if os.path.isfile(template_filepath) is False:
        raise RuntimeError(f" file not found / {template_filepath}")

    with open(template_filepath) as f:
        content = f.read()
        for key, value in os.environ.items():
            content = content.replace(f"${key}", value)

        print(content)
