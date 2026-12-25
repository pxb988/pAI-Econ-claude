"""读一条终端命令，找出每一段真正执行的程序，以及它会写入哪些文件。供本目录的 hook 共用。

    for command in shell_commands.read("cd ws && lean x.lean > out.txt", cwd="/repo"):
        command.program   # "cd"，然后是 "lean"
        command.args      # ["ws"]，然后是 ["x.lean"]
        command.writes    # []，然后是 [Write(path="/repo/ws/out.txt", how="replace")]

只读文字，不执行任何东西；为了展开通配符、判断目标是不是文件夹，会看一眼磁盘。

- 会拆开 `;`、`&&`、`||`、`|`、`&`、换行、括号、`$(…)`、反引号、`bash -c`、`eval`，跳过 `sudo`、`env` 这类前缀。
- 引号、注释和 heredoc 正文里的文字不当作命令。
- 认得同一条命令里的 `cd` 和 `名称=值`，以及环境变量、`~`、通配符和 `{a,b}`。
- `for` 循环按每个取值各走一遍，所以循环体里的命令可能出现多次。
- 认不出的变量记为 None：它在参数里就是 None，在路径里就不报告这次写入。
- 语法读不懂时抛出 Unreadable，由调用者放行。

看不到的写法：从管道传给 xargs 或 while read 的文件名，以及别的程序内部的读写。
"""

import glob
import os
import re
from typing import Iterator, List, NamedTuple, Optional

ADD, REPLACE, REMOVE = "add", "replace", "remove"


class Unreadable(ValueError):
    """命令的语法读不懂，例如引号没有闭合。"""


class Write(NamedTuple):
    path: str  # 绝对路径，没有解析 `..` 和软链接；mv、cp 的目标是文件夹时，已补上文件名
    how: str   # ADD 保留原内容；REPLACE 覆盖或改写；REMOVE 删除或移走（可能是整个文件夹）


class Command(NamedTuple):
    program: Optional[str]     # 去掉目录后的程序名；只有重定向、是 fi 这类控制词、或名字认不出时是 None
    args: List[Optional[str]]
    writes: List[Write]
    cwd: Optional[str]         # 执行到这里时所在的文件夹；cd 到了认不出的地方就是 None


def read(text: str, cwd: str) -> List[Command]:
    return list(_Shell(cwd, {}).run(_Reader(text).items()))


# ---- 语法：文字 → 命令和分组 ------------------------------------------------

_REDIRECT = re.compile(r"(?:[0-9]+|&)?(<<<|<<-|<<|<>|<&|<\(|<|>>|>\||>&|>\(|>)")
_ASSIGNMENT = re.compile(r"([A-Za-z_][A-Za-z0-9_]*)\+?=")
_KEYWORDS = {"if", "then", "else", "elif", "do", "while", "until", "!", "{", "coproc"}
_NAME = re.compile(r"\$(?:\{([A-Za-z_][A-Za-z0-9_]*)\}|([A-Za-z_][A-Za-z0-9_]*))")


class _Part(NamedTuple):
    kind: str            # text、var（变量名）、group（$(…) 里的命令）、unknown
    value: object
    quoted: bool = True  # 没加引号的文字才会展开 `~` 和通配符


class _Simple(NamedTuple):
    words: list          # 每个词是一串 _Part
    redirects: list      # (符号, 词)


class _Group(NamedTuple):
    items: list


def _plain(word: list) -> Optional[str]:
    """没加引号、也没有变量的词；其他情况是 None。"""
    return word[0].value if len(word) == 1 and not word[0].quoted else None


class _Reader:
    def __init__(self, text: str):
        self.text = text
        self.at = 0

    def items(self, closer: str = "") -> list:
        """读到 closer（右括号）或结尾为止。"""
        items: list = []
        words: list = []
        redirects: list = []
        heredocs: list = []
        cases = 0  # 还没遇到 esac 的 case；这期间的右括号属于 `模式)`
        pattern = 0  # case 的模式从 items 的哪里开始；`a|b)` 里的 a 会先被当成一条命令

        def finish():
            nonlocal words, redirects
            if words or redirects:
                items.append(_Simple(words, redirects))
            words, redirects = [], []

        while self.at < len(self.text):
            char = self.text[self.at]
            redirect = _REDIRECT.match(self.text, self.at)
            if self.text.startswith("\\\n", self.at):
                self.at += 2
            elif char in " \t\r":
                self.at += 1
            elif char == "\n":
                finish()
                self.at += 1
                while heredocs:
                    self.skip_heredoc(*heredocs.pop(0))
            elif char == "#":
                self.at = self.find("\n", or_end=True)
            elif redirect:
                self.at = redirect.end()
                operator = redirect.group(1)
                if operator.endswith("("):
                    words.append([_Part("group", self.items(")"))])
                    continue
                self.skip_blanks()
                if self.text[self.at:self.at + 2] in ("<(", ">("):  # 例如 `done < <(ls)`，不涉及文件
                    continue
                target = self.word()
                if not target:
                    raise Unreadable("重定向后面没有文件")
                if operator in ("<<", "<<-"):
                    heredocs.append(("".join(str(part.value) for part in target), operator == "<<-"))
                redirects.append((operator, target))
            elif char in ";|&":
                finish()
                if self.text.startswith(";;", self.at):
                    pattern = len(items)
                self.at += 1
            elif char == "(" and any(_plain(word) == "[[" for word in words):
                self.skip_parentheses()
            elif char == "(":
                finish()
                if self.text.startswith("((", self.at):
                    self.skip_parentheses()
                else:
                    self.at += 1
                    items.append(_Group(self.items(")")))
            elif char == ")":
                self.at += 1
                if closer and not cases:
                    finish()
                    return items
                if cases:
                    del items[pattern:]
                words, redirects = [], []
            else:
                word = self.word()
                if all(_plain(earlier) in _KEYWORDS for earlier in words):
                    cases += {"case": 1, "esac": -1}.get(_plain(word), 0)
                    if _plain(word) == "case":
                        pattern = len(items) + 1  # 跳过 `case … in` 这一条本身
                words.append(word)
        if closer:
            raise Unreadable("括号没有闭合")
        finish()
        return items

    def word(self) -> list:
        parts: list = []
        while self.at < len(self.text) and self.text[self.at] not in " \t\r\n;|&<>)":
            char = self.text[self.at]
            if char == "(":
                array = len(parts) == 1 and parts[0].kind == "text" and _ASSIGNMENT.fullmatch(parts[0].value)
                function = self.text.startswith("()", self.at)
                if not array and (not parts or function or _plain(parts) in _KEYWORDS):
                    break
                self.skip_parentheses()  # 数组 `名称=(…)`，或 zsh 的通配符 `*.(a|b)`
                parts.append(_Part("unknown", None))
                continue
            if char == "'":
                end = self.find("'", self.at + 1)
                parts.append(_Part("text", self.text[self.at + 1:end]))
                self.at = end + 1
            elif char == '"':
                self.double_quotes(parts)
            elif char == "\\":
                if self.text[self.at + 1:self.at + 2] != "\n":
                    parts.append(_Part("text", self.text[self.at + 1:self.at + 2]))
                self.at += 2
            elif char in "$`":
                parts.append(self.expansion(quoted=False))
            else:
                run = re.compile(r"[^\s;|&<>()'\"\\$`]+|.", re.S).match(self.text, self.at).group()
                parts.append(_Part("text", run, quoted=False))
                self.at += len(run)
        return parts

    def double_quotes(self, parts: list) -> None:
        self.at += 1
        parts.append(_Part("text", ""))
        while self.at < len(self.text):
            char = self.text[self.at]
            if char == '"':
                self.at += 1
                return
            if char in "$`":
                parts.append(self.expansion(quoted=True))
            elif char == "\\" and self.text[self.at + 1:self.at + 2] in ("$", "`", '"', "\\", "\n"):
                parts.append(_Part("text", self.text[self.at + 1].strip("\n")))
                self.at += 2
            else:
                run = re.compile(r'[^"\\$`]+|.', re.S).match(self.text, self.at).group()
                parts.append(_Part("text", run))
                self.at += len(run)
        raise Unreadable("双引号没有闭合")

    def expansion(self, quoted: bool) -> _Part:
        """从 `$` 或反引号开始的一段。"""
        text, start = self.text, self.at
        if text[start] == "`":
            end = re.compile(r"(?:[^`\\]|\\.)*`", re.S).match(text, start + 1)
            if not end:
                raise Unreadable("反引号没有闭合")
            self.at = end.end()
            return _Part("group", _Reader(end.group()[:-1].replace("\\`", "`")).items())
        name = _NAME.match(text, start)
        if name:
            self.at = name.end()
            return _Part("var", name.group(1) or name.group(2))
        following = text[start + 1:start + 2]
        if following == "(":
            self.at += 1
            if text.startswith("((", self.at):
                self.skip_parentheses()
                return _Part("unknown", None)
            self.at += 1
            group = self.items(")")
            return _Part("var", "PWD") if text[start:self.at] == "$(pwd)" else _Part("group", group)
        if following == "{":
            self.at = self.find("}") + 1
            return _Part("unknown", None)
        if following == "'" and not quoted:
            end = re.compile(r"(?:[^'\\]|\\.)*'", re.S).match(text, start + 2)
            if not end:
                raise Unreadable("引号没有闭合")
            self.at = end.end()
            return _Part("text", re.sub(r"\\(.)", r"\1", end.group()[:-1], flags=re.S))
        self.at += 1
        if following and following in "0123456789@*#?$!-":
            self.at += 1
            return _Part("unknown", None)
        return _Part("text", "$")

    def find(self, char: str, start: Optional[int] = None, or_end: bool = False) -> int:
        found = self.text.find(char, self.at if start is None else start)
        if found < 0 and not or_end:
            raise Unreadable(f"没有找到配对的 {char}")
        return len(self.text) if found < 0 else found

    def skip_blanks(self) -> None:
        while self.text[self.at:self.at + 1] in (" ", "\t"):
            self.at += 1

    def skip_parentheses(self) -> None:
        depth = 0
        for match in re.compile(r"[()]").finditer(self.text, self.at):
            depth += 1 if match.group() == "(" else -1
            if depth == 0:
                self.at = match.end()
                return
        raise Unreadable("括号没有闭合")

    def skip_heredoc(self, delimiter: str, tabs: bool) -> None:
        while self.at < len(self.text):
            end = self.find("\n", or_end=True)
            line = self.text[self.at:end]
            self.at = min(end + 1, len(self.text))
            if (line.lstrip("\t") if tabs else line) == delimiter:
                return


# ---- 含义：每条命令执行什么、写哪里 ------------------------------------------

# 放在真正的程序前面的命令 → 它自己哪些单字母选项后面还要跟一个值。
_PREFIXES = {
    "sudo": "CDghpRrTtu", "env": "CSuP", "nohup": "", "nice": "n", "time": "fo", "timeout": "ks", "gtimeout": "ks", "command": "",
    "builtin": "", "exec": "a", "noglob": "", "caffeinate": "tw", "xargs": "EIJLnPRSs",
}
_CONTROL = {"for", "case", "esac", "fi", "done", "}"}
_SHELLS = {"bash", "sh", "zsh", "dash", "ksh"}
_DECLARE = {"export", "declare", "typeset", "local", "readonly"}


class _Shell:
    """按顺序走一遍命令，记住当前文件夹和变量。"""

    def __init__(self, cwd: Optional[str], variables: dict):
        self.cwd = cwd
        self.variables = variables

    def copy(self) -> "_Shell":
        return _Shell(self.cwd, dict(self.variables))

    def run(self, items: list) -> Iterator[Command]:
        at = 0
        while at < len(items):
            item = items[at]
            at += 1
            if isinstance(item, _Simple) and "for" in _leading(item):
                end = _loop_end(items, at)
                yield from self.simple(item)
                yield from self.loop(item, items[at:end])
                at = end
                continue
            if isinstance(item, _Group):
                yield from self.copy().run(item.items)
                continue
            for word in item.words + [target for _, target in item.redirects]:
                for part in word:
                    if part.kind == "group":
                        yield from self.copy().run(part.value)
            yield from self.simple(item)

    def loop(self, head: _Simple, body: list) -> Iterator[Command]:
        """`for 名称 in 取值…` 的循环体，每个取值走一遍。"""
        words = head.words[_leading(head).index("for") + 1:]
        name = self.value(words[0]) if words else None
        for value in [value for word in words[2:] for value in self.expand(word)] or [None]:
            if name:
                self.variables[name] = value
            yield from self.run(body)

    def simple(self, item: _Simple) -> Iterator[Command]:
        redirected = self.redirected(item.redirects)
        words = self.executed(item.words)
        name = self.value(words[0]) if words else None
        program = os.path.basename(name) if name else None
        if program in _WRITERS:
            args = [value for word in words[1:] for value in self.expand(word)]
            writes = _WRITERS[program](self, args)
        else:
            args = [self.value(word) for word in words[1:]]
            writes = []
        if program in _CONTROL:
            yield Command(None, [], redirected, self.cwd)
        elif program or redirected:
            yield Command(program, args, redirected + writes, self.cwd)

        if program in ("cd", "pushd", "popd"):
            self.change_folder(program, args)
        elif program in _DECLARE:
            for word in words[1:]:
                self.assign(word)
        elif program == "eval" and None not in args:
            yield from self.run(_Reader(" ".join(args)).items())
        elif program in _SHELLS:
            script = _script(args)
            if script is not None:
                yield from self.copy().run(_Reader(script).items())

    def executed(self, words: list) -> list:
        """真正执行的程序和它的参数：去掉关键字、sudo 这类前缀和只对这条命令有效的赋值。

        整段都是赋值时没有程序，记下变量，返回空列表。
        """
        while words:
            if all(map(_is_assignment, words)):
                for word in words:
                    self.assign(word)
                return []
            head = self.value(words[0]) or ""
            if head in _KEYWORDS or _is_assignment(words[0]):
                words = words[1:]
                continue
            program = os.path.basename(head)
            if program not in _PREFIXES:
                break
            at = 1
            while at < len(words):
                option = self.value(words[at]) or ""
                if not option.startswith("-"):
                    break
                at += 2 if len(option) == 2 and option[1] in _PREFIXES[program] else 1
            if program in ("timeout", "gtimeout"):
                at += 1
            if at >= len(words) or (program == "command" and at > 1):  # `command -v lean` 只是查询
                break
            words = words[at:]
        return words

    def assign(self, word: list) -> None:
        if _is_assignment(word):
            match = _ASSIGNMENT.match(word[0].value)
            rest = [_Part("text", word[0].value[match.end():], quoted=False)] + word[1:]
            self.variables[match.group(1)] = None if "+=" in match.group() else self.value(rest)

    def change_folder(self, program: str, args: list) -> None:
        targets = [arg for arg in args if arg is None or arg == "-" or not arg.startswith("-")]
        target = targets[0] if targets else os.path.expanduser("~")
        if program == "popd" or target in (None, "-"):
            self.cwd = None
        else:
            path = self.locate(target)
            self.cwd = path and os.path.normpath(path)

    def lookup(self, name: str) -> Optional[str]:
        if name == "PWD":
            return self.cwd
        return self.variables[name] if name in self.variables else os.environ.get(name)

    def value(self, word: list) -> Optional[str]:
        """这个词的文字；含有认不出的部分时是 None。"""
        texts = [part.value if part.kind == "text" else self.lookup(part.value) if part.kind == "var" else None
                 for part in word]
        if None in texts:
            return None
        text = "".join(texts)
        return os.path.expanduser(text) if word and not word[0].quoted and text.startswith("~") else text

    def expand(self, word: list) -> List[Optional[str]]:
        """展开没加引号的 `{a,b}` 和通配符；通配符没有匹配时保留原样。"""
        for at, part in enumerate(word):
            braces = None if part.quoted else re.search(r"\{([^{}]*,[^{}]*)\}", part.value)
            if braces:
                before, after = part.value[:braces.start()], part.value[braces.end():]
                return [text for choice in braces.group(1).split(",") for text in self.expand(
                    word[:at] + [part._replace(value=before + choice + after)] + word[at + 1:])]
        text = self.value(word)
        if text is None or not any(not part.quoted and re.search(r"[*?[]", part.value) for part in word):
            return [text]
        pattern = "".join(
            part.value if not part.quoted else glob.escape(self.value([part])) for part in word)
        pattern = self.locate(os.path.expanduser(pattern), escape=True)
        return (sorted(glob.glob(pattern, recursive=True)) if pattern else []) or [text]

    def locate(self, path: Optional[str], escape: bool = False) -> Optional[str]:
        """绝对路径；算不出来时是 None。"""
        if not path or os.path.isabs(path):
            return path or None
        if self.cwd is None:
            return None
        return os.path.join(glob.escape(self.cwd) if escape else self.cwd, path)

    def writes(self, paths: list, how: str) -> List[Write]:
        return [Write(path, how) for path in map(self.locate, paths) if path]

    def redirected(self, redirects: list) -> List[Write]:
        writes = []
        for operator, word in redirects:
            target = self.value(word)
            if operator == ">>":
                writes += self.writes([target], ADD)
            elif operator in (">", ">|") or (operator == ">&" and not re.fullmatch(r"[0-9]+-?|-", target or "-")):
                writes += self.writes([target], REPLACE)
        return writes


def _leading(item) -> List[Optional[str]]:
    """一条命令开头的控制词，例如 `do for f in …` 是 ["do", "for"]。"""
    words = [_plain(word) for word in item.words] if isinstance(item, _Simple) else []
    count = next((at for at, word in enumerate(words) if word not in _KEYWORDS), len(words))
    return words[:count + 1] if words[count:count + 1] in (["for"], ["done"]) else words[:count]


def _loop_end(items: list, start: int) -> int:
    """从循环体的开头找到与它配对的 done；没有 done（zsh 的简写）就算到最后。"""
    depth = 1
    for at in range(start, len(items)):
        leading = _leading(items[at])
        depth += sum(word in ("for", "while", "until") for word in leading) - ("done" in leading)
        if depth == 0:
            return at
    return len(items)


def _is_assignment(word: list) -> bool:
    return word[0].kind == "text" and not word[0].quoted and bool(_ASSIGNMENT.match(word[0].value))


def _split(args: list) -> tuple:
    """分成 (选项, 其余参数)；`--` 之后都不是选项。"""
    end = args.index("--") if "--" in args else len(args)
    options = [arg for arg in args[:end] if arg and arg.startswith("-") and arg != "-"]
    return options, [arg for arg in args[:end] if arg not in options] + args[end + 1:]


def _script(args: list) -> Optional[str]:
    """`bash -c '脚本'` 里的脚本。"""
    for at, arg in enumerate(args):
        if re.fullmatch(r"-[A-Za-z]*c[A-Za-z]*", arg or ""):
            return next((later for later in args[at + 1:] if not (later or "").startswith("-")), None)
    return None


def _tee(shell: _Shell, args: list) -> List[Write]:
    options, files = _split(args)
    adds = any(option == "--append" or re.fullmatch(r"-[a-z]*a[a-z]*", option) for option in options)
    return shell.writes(files, ADD if adds else REPLACE)


def _rm(shell: _Shell, args: list) -> List[Write]:
    return shell.writes(_split(args)[1], REMOVE)


def _sed(shell: _Shell, args: list) -> List[Write]:
    options, rest = _split(args)
    if not any(re.match(r"--in-place|-[A-Za-z]*?[iI]", option) for option in options):
        return []
    # rest 里可能混着 sed 自己的脚本，它不会恰好是一个文件的路径。
    return shell.writes(rest, REPLACE)


def _copy(shell: _Shell, args: list) -> List[Write]:
    *sources, target = _split(args)[1] or [None]
    folder = shell.locate(target)
    if not folder or not sources:
        return []
    if not os.path.isdir(folder):
        return [Write(folder, REPLACE)]
    return [Write(os.path.join(folder, os.path.basename(source.rstrip("/"))), REPLACE) for source in sources if source]


def _cp(shell: _Shell, args: list) -> List[Write]:
    writes = _copy(shell, args)
    *sources, target = _split(args)[1] or [None]
    folder = shell.locate(target)
    for source in filter(None, map(shell.locate, sources)):
        if folder and os.path.isdir(folder) and os.path.isdir(source):  # 整个文件夹：里面的文件逐个覆盖过去
            only_contents = source.endswith(("/", "/."))  # macOS 的 cp：`来源/` 只复制里面的内容
            base = folder if only_contents else os.path.join(folder, os.path.basename(source))
            for inside, _, names in os.walk(source):
                writes += [Write(os.path.normpath(os.path.join(base, os.path.relpath(inside, source), name)), REPLACE)
                           for name in names]
    return writes


def _mv(shell: _Shell, args: list) -> List[Write]:
    return shell.writes(_split(args)[1][:-1], REMOVE) + _copy(shell, args)


_WRITERS = {"tee": _tee, "rm": _rm, "sed": _sed, "cp": _cp, "mv": _mv}
