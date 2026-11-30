"""
entry point: checks the argument, starts the app
"""

try:
    import sys
    from parser import Parser
    import json
    from typing import Any
except Exception as e:
    print("Importing problem", file=sys.stderr)
    print(e, file=sys.stderr)
    sys.exit(1)
except BaseException as e:
    print("Program force stop", file=sys.stderr)
    sys.exit(1)


class EntryPoint:
    """
    class entry point for the pac-man modul
    """

    def __init__(self, file_name: str) -> None:
        self.file_name = file_name

    @staticmethod
    def check_arg() -> None:
        """
        function check that exactaly 1 argument passed
        """
        if len(sys.argv) != 2:
            print("Program must take exactly ", end="", file=sys.stderr)
            print("one argument: a configuration file ", file=sys.stderr)
            sys.exit(1)

    def check_file(self) -> None:
        """
        function check that the file is .json and we can open it
        """
        if not self.file_name.endswith(".json"):
            print("File config should be .json", file=sys.stderr)
            sys.exit(1)
        try:
            with open(self.file_name, encoding="utf-8"):
                ...
        except OSError as e:
            print("File config problem", file=sys.stderr)
            print(e, file=sys.stderr)
            sys.exit(1)

    def call_parsing(self) -> dict[str:Any]:
        parser: Parser = Parser(self.file_name)
        data_str: str = parser.remove_commentaires()
        data_dict: dict[Any:Any] = parser.json_transform(data_str)
        data: dict[str:Any] = parser.keys_match(data_dict)
        return data


if __name__ == "__main__":
    # try:
    EntryPoint.check_arg()
    entry: EntryPoint = EntryPoint(sys.argv[1])
    entry.check_file()
    parsed_data: dict[str:Any] = entry.call_parsing()
    print(parsed_data)
# except Exception as e:
#     print(e,file=sys.stderr)
# except BaseException as e:
#     print("Program force stop",file=sys.stderr)
