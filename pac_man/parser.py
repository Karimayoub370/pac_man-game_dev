import sys
import random
from typing import Any
import json
import re

class Parser:
    def __init__(self, path_file: str) -> None:
        self.path_file = path_file

    def remove_commentaires(self) -> str:
        """
        remove commentaires and replace missing key with null value
        """
        try:
            res: str = ""
            with open(self.path_file, encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line == "" or line.startswith("#") or line.startswith("//"):
                        continue
                    line = re.sub(r'("[^"]+"\s*:\s*)(?=,|})',r'\1"null"',line)
                    res += line + "\n"
            return res
        except Exception as e:
            print(e, file=sys.stderr)

    def json_transform(self, data: str) -> dict[Any:Any]:
        """
        we load json file
        """
        try:
            res = json.loads(data)

        except Exception as e:
            print("Error in jsonformat:", file=sys.stderr)
            print(e, file=sys.stderr)
            return {}
        if isinstance(res, list):
            return {}
        return res

    def keys_match(self, data: dict[Any:Any]) -> dict[str:Any]:
        """
        matching keys and print errors and return default and change the values valid
        """
        res: dict[str:Any] = {
            "highscore_filename": "highscore.txt",
            "levels": [
                {"width": random.randint(10, 30), "height": random.randint(10, 30)}
                for _ in range(10)
            ],
            "lives": 3,
            "pacgum": 42,
            "points_per_pacgum": 10,
            "points_per_super_pacgum": 50,
            "points_per_ghost": 200,
            "seed": 42,
            "level_max_time": 90,
        }
        try:
            for k, v in data.items():
                if k == "highscore_filename":
                    if len(v) > 4 and v.endswith(".txt"):
                        res["highscore_filename"] = v
                    else:
                        print("file highscore should be .txt format", file=sys.stderr)
                elif k == "lives":
                    if isinstance(v, int):
                        if v >= 1:
                            res["lives"] = v
                        else:
                            print("key lives should be positive", file=sys.stderr)
                    else:
                        print("key lives should be int", file=sys.stderr)
                elif k == "pacgum":
                    if isinstance(v, int):
                        if v >= 1:
                            res["pacgum"] = v
                        else:
                            print("key pacgum should be positive", file=sys.stderr)
                    else:
                        print("key pacgum should be int", file=sys.stderr)
                elif k == "points_per_pacgum":
                    if isinstance(v, int):
                        if v >= 1:
                            res["points_per_pacgum"] = v
                        else:
                            print(
                                "key points_per_pacgum should be positive",
                                file=sys.stderr,
                            )
                    else:
                        print("key points_per_pacgum should be int", file=sys.stderr)
                elif k == "points_per_super_pacgum":
                    if isinstance(v, int):
                        if v >= 1:
                            res["points_per_super_pacgum"] = v
                        else:
                            print(
                                "key points_per_super_pacgum should be positive",
                                file=sys.stderr,
                            )
                    else:
                        print(
                            "key points_per_super_pacgum should be int", file=sys.stderr
                        )
                elif k == "points_per_ghost":
                    if isinstance(v, int):
                        if v >= 1:
                            res["points_per_ghost"] = v
                        else:
                            print(
                                "key points_per_ghost should be positive",
                                file=sys.stderr,
                            )
                    else:
                        print("key points_per_ghost should be int", file=sys.stderr)
                elif k == "seed":
                    if isinstance(v, int):
                        if v >= 1:
                            res["seed"] = v
                        else:
                            print("key seed should be positive", file=sys.stderr)
                    else:
                        print("key seed should be int", file=sys.stderr)
                elif k == "level_max_time":
                    if isinstance(v, int):
                        if v >= 30:
                            res["level_max_time"] = v
                        else:
                            print(
                                "key level_max_time should be sup to 30sec minimum",
                                file=sys.stderr,
                            )
                    else:
                        print("key level_max_time should be int", file=sys.stderr)
                elif k == "levels":
                    if isinstance(v, list):
                        if len(v) < 10:
                            print(
                                "levels section should min have 10 levels",
                                file=sys.stderr,
                            )
                        elif len(v) > 10:
                            len_level: int = 0
                            for i in range(len(v)):
                                if isinstance(v[i], dict):
                                    len_level += 1
                            if len_level == 0:
                                len_level = 10
                            res["levels"] = [
                                {
                                    "width": random.randint(10, 30),
                                    "height": random.randint(10, 30),
                                }
                                for _ in range(len_level)
                            ]
                        for i in range(len(v)):
                            if isinstance(v[i], dict):
                                for kk, vv in v[i].items():
                                    if kk == "width":
                                        if isinstance(vv, int):
                                            if vv >= 10 and vv <= 150:
                                                res["levels"][i]["width"] = vv
                                            else:
                                                print(
                                                    f"width '{vv}' should be sup to 10",
                                                    file=sys.stderr,
                                                )
                                        else:
                                            print(
                                                f"width '{vv}' should be int",
                                                file=sys.stderr,
                                            )
                                    elif kk == "height":
                                        if isinstance(vv, int):
                                            if vv >= 10 and vv <= 150:
                                                res["levels"][i]["height"] = vv
                                            else:
                                                print(
                                                    f"height '{vv}' should be sup to 10",
                                                    file=sys.stderr,
                                                )
                                        else:
                                            print(
                                                f"height '{vv}' should be int",
                                                file=sys.stderr,
                                            )
                                    else:
                                        print(
                                            f"this key '{kk}' have no sense",
                                            file=sys.stderr,
                                        )
                            else:
                                print(
                                    f"'{v[i]}' should be dict with width and height keys",
                                    file=sys.stderr,
                                )
                    else:
                        print("levels value should be list of dict", file=sys.stderr)
                else:
                    print(f"this key '{k}' is have no sense", file=sys.stderr)
        except Exception as e:
            print(e, file=sys.stderr)
        return res
