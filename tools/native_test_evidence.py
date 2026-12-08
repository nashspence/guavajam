"""Observed test execution, independent of normative promises and optional products."""
import hashlib
import inspect
import os
from pathlib import Path, PurePosixPath
import platform
import re
import subprocess
import sys
import tempfile
import unittest

from guavajam.contracts.encoding import PROFILE as ENCODING, canonical, digest

SCHEMA = "guavajam.test-execution.v1"
MAX_BYTES = 16 * 1024 * 1024
MAX_INPUTS = 10_000
STATUSES = {"passed","failed","not-executed","unsupported"}


def flatten(suite):
    for item in suite:
        if isinstance(item,unittest.TestSuite):
            yield from flatten(item)
        else:
            yield item


def source_inputs(root, test_root, suite):
    root,test_root = Path(root).resolve(),Path(test_root).resolve()
    paths = subprocess.check_output(["git","ls-files","-z","--cached"],cwd=root).split(b"\0")
    tracked = {raw.decode("utf-8") for raw in paths if raw}
    selected = input_names(tracked, test_root.relative_to(root).as_posix())
    if len(selected) > MAX_INPUTS:
        raise ValueError("test source inventory exceeds its finite profile")
    for test in flatten(suite):
        origin = Path(inspect.getfile(type(test))).resolve()
        if not origin.is_relative_to(test_root) or origin.relative_to(root).as_posix() not in selected:
            raise ValueError("an executed test lacks a tracked source owner")
    return hash_inputs(root,selected)



def input_names(tracked, test_root):
    """Source closure is selected before reading any execution observations."""
    base = PurePosixPath(test_root)
    if base.is_absolute() or ".." in base.parts or base.as_posix() != test_root:
        raise ValueError("test root must be repository relative")
    selected = {"tools/run_tests.py", "tools/native_test_evidence.py", "tools/workspace.py", "release/contract.toml"}
    selected.update(name for name in tracked if PurePosixPath(name).is_relative_to(base)
                    or PurePosixPath(name).is_relative_to("tests/support"))
    if not selected <= set(tracked):
        raise ValueError("test runner inputs must be tracked by the selected software")
    return selected


def hash_inputs(root,names):
    root=Path(root).resolve()
    result={}
    for name in sorted(names):
        path=root/name
        if (not path.is_relative_to(root) or path.is_symlink() or not path.is_file()
                or path.resolve() != path):
            raise ValueError("evidence source must be a regular owned input")
        with path.open("rb") as stream:
            result[name]=hashlib.file_digest(stream,"sha256").hexdigest()
    return result


class ExecutionResult(unittest.TextTestResult):
    def __init__(self,stream,descriptions,verbosity,*,identities):
        super().__init__(stream,descriptions,verbosity)
        self.observed = dict.fromkeys(identities,"not-executed")
        self.unexpected = {}

    def status(self,test,status):
        identity = test.id()
        target = self.observed if identity in self.observed else self.unexpected
        if target.get(identity) != "failed":
            target[identity] = status

    def addSuccess(self,test):
        super().addSuccess(test)
        self.status(test,"passed")

    def addFailure(self,test,err):
        super().addFailure(test,err)
        self.status(test,"failed")

    def addError(self,test,err):
        super().addError(test,err)
        self.status(test,"failed")

    def addSkip(self,test,reason):
        super().addSkip(test,reason)
        self.status(test,"not-executed")

    def addExpectedFailure(self,test,err):
        super().addExpectedFailure(test,err)
        self.status(test,"unsupported")

    def addUnexpectedSuccess(self,test):
        super().addUnexpectedSuccess(test)
        self.status(test,"failed")

    def addSubTest(self,test,subtest,err):
        super().addSubTest(test,subtest,err)
        if err is not None:
            self.status(test,"failed")


def execute(suite,*,package,version,inputs,stream=None):
    identities = [test.id() for test in flatten(suite)]
    if not identities or len(identities) != len(set(identities)):
        raise ValueError("test execution requires nonempty unique discovered tests")
    runner = unittest.TextTestRunner(stream=stream, resultclass=lambda *args:
        ExecutionResult(*args,identities=identities))
    result = runner.run(suite)
    passed = result.wasSuccessful() and not result.unexpected and all(
        status == "passed" for status in result.observed.values())
    return {"schema":SCHEMA,"encoding":ENCODING,"package":package,"version":version,
            "environment":{"python":platform.python_version(),"implementation":platform.python_implementation(),
                           "platform":sys.platform,"machine":platform.machine()},
            "source_inputs":inputs,"tests_run":result.testsRun,"tests":result.observed,
            "unexpected":result.unexpected,"passed":passed}


def require_execution(record,*,required,package,version):
    """A referenced name is not an execution; every required observation must pass."""
    if (type(record) is not dict or record.keys() != {"schema","encoding","package","version","environment",
            "source_inputs","tests_run","tests","unexpected","passed"}
            or record["schema"] != SCHEMA or record["encoding"] != ENCODING
            or record["package"] != package or record["version"] != version):
        raise ValueError("execution identity differs from its selected artifact owner")
    if (type(record["tests"]) is not dict or not record["tests"]
            or any(type(name) is not str or status not in STATUSES for name,status in record["tests"].items())
            or type(record["tests_run"]) is not int or record["tests_run"] != len(record["tests"])
            or record["passed"] is not True or record["unexpected"] != {}
            or any(status != "passed" for status in record["tests"].values())):
        raise ValueError("required conformance was failed, unsupported or not executed")
    if not required or not set(required) <= record["tests"].keys():
        raise ValueError("a required test has no executed observation")
    if (type(record["source_inputs"]) is not dict or not record["source_inputs"]
            or type(record["environment"]) is not dict
            or record["environment"].keys() != {"python","implementation","platform","machine"}
            or any(type(value) is not str or not value for value in record["environment"].values())):
        raise ValueError("execution lacks source or environment identity")
    if any(type(name) is not str or not name or type(value) is not str
           or re.fullmatch(r"[0-9a-f]{64}",value) is None for name,value in record["source_inputs"].items()):
        raise ValueError("execution source identities are not exact SHA-256 digests")
    return record


def write_new(path,value,*,source_root):
    path = Path(path).expanduser().absolute()
    if (path.resolve() != path or path.is_relative_to(Path(source_root).resolve())
            or not path.parent.is_dir()):
        raise ValueError("execution output requires an external canonical parent")
    raw = canonical(value)
    if len(raw) > MAX_BYTES:
        raise ValueError("execution evidence exceeds its finite profile")
    descriptor = os.open(path,os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,0o600)
    with os.fdopen(descriptor,"wb") as stream:
        stream.write(raw)
    return digest(raw)



def write_bundle(path,files,*,source_root):
    """Publish a complete external evidence set in one directory rename."""
    output=Path(path).expanduser().absolute()
    if (output.exists() or output.is_symlink() or output.resolve()!=output
            or output.is_relative_to(Path(source_root).resolve()) or not output.parent.is_dir()
            or type(files) is not dict or not files or len(files)>16
            or any(type(name) is not str or re.fullmatch(r"[A-Z][A-Z0-9_-]{0,64}[.]json",name) is None for name in files)):
        raise ValueError("evidence bundle requires a new external directory and owned simple names")
    claim=output.with_name(output.name+".writing")
    descriptor=os.open(claim,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    os.close(descriptor)
    try:
        with tempfile.TemporaryDirectory(prefix=".conformance-",dir=output.parent) as pending:
            staging=Path(pending)/"complete";staging.mkdir(mode=0o700)
            for name,value in sorted(files.items()):
                write_new(staging/name,value,source_root=source_root)
            if output.exists() or output.is_symlink():
                raise ValueError("evidence destination acquired by another owner")
            staging.rename(output)
    finally:
        claim.unlink()
