"""Execution receipts checked against independent release-specific requirements."""
from native_test_evidence import require_execution
from .requirements import validate as validate_requirements, verifier_inputs

MATRIX_SCHEMA="guavajam.artifact-matrix-evidence.v1"


def behavior_observations(execution, *, component, version, families):
    result = {}
    for name, family in sorted(families.items()):
        bindings = family["obligations"]
        required = {test for tests in bindings.values() for test in tests}
        require_execution(execution, required=required, package=component, version=version)
        result[name] = {"qualification_scope": family["qualification_scope"], "obligations": {
            identity: {"tests": list(tests), "status": "passed"}
            for identity, tests in sorted(bindings.items())}}
    return result


def verify_matrix(matrix,*,inventory,required_components,expected_sources,expected_tools,expected_observations,expected_requirements):
    """Check retained observations against independently selected artifacts and source."""
    from guavajam.contracts.encoding import PROFILE,canonical,digest
    validate_requirements(expected_requirements)
    if (type(matrix) is not dict or matrix.keys() != {"schema","encoding","qualification_scope","artifacts",
            "artifact_set_sha256","tool_inputs","native_observations","executions","requirements"}
            or matrix["schema"] != MATRIX_SCHEMA
            or matrix["encoding"] != PROFILE or matrix["qualification_scope"] != "isolated-distributions"
            or matrix["artifacts"] != inventory
            or matrix["artifact_set_sha256"] != digest(canonical(inventory))
            or matrix["native_observations"] != expected_observations
            or matrix["requirements"] != expected_requirements):
        raise ValueError("artifact evidence is not bound to the exact selected inventory")
    if (not required_components or type(matrix["executions"]) is not dict
            or matrix["executions"].keys() != set(required_components)
            or expected_sources.keys() != set(required_components)
            or expected_requirements["components"].keys() != set(required_components)
            or type(matrix["tool_inputs"]) is not dict or not matrix["tool_inputs"] or matrix["tool_inputs"] != expected_tools):
        raise ValueError("artifact matrix has missing or unowned required executions")
    observed=matrix["native_observations"]
    if observed:
        from .authentication import sha256
        from workspace import CONTRACT_RENDERER_NAME
        if (type(observed) is not dict or observed.keys()!={"sha256","components"}
                or type(observed["components"]) is not dict or not observed["components"]):
            raise ValueError("installed native observations are missing or unowned")
        sha256(observed["sha256"])
        for owner,item in observed["components"].items():
            observer=CONTRACT_RENDERER_NAME if owner=="guavajam" else owner
            if (type(item) is not dict or item.keys()!={"sha256","observer","installed"}
                    or observer not in matrix["executions"] or item["observer"]!=observer
                    or item["installed"]!=matrix["executions"][observer]["installed"]):
                raise ValueError("native observation came from another runtime matrix")
            sha256(item["sha256"])
    for component,execution in matrix["executions"].items():
        fields={"installed","sdist_content_parity","installed_smoke","test_execution","behavior_observations"}
        if (type(execution) is not dict or execution.keys() != fields
                or execution["sdist_content_parity"] != "passed" or execution["installed_smoke"] != "passed"):
            raise ValueError("selected artifact checks were not executed successfully")
        selected={name:item for name,item in inventory.items() if item["component"] in {"guavajam",component}
                  and item["format"] == "wheel"}
        own=[item for item in selected.values() if item["component"] == component]
        core=[item for item in selected.values() if item["component"] == "guavajam"]
        if len(own) != 1 or len(core) != 1 or sorted(execution["installed"]) != sorted(selected):
            raise ValueError("runtime evidence selected a different installed artifact matrix")
        observed=execution["test_execution"]
        selected_requirements = expected_requirements["components"][component]
        required = set(selected_requirements["tests"])
        require_execution(observed,required=required,package=component,version=own[0]["version"])
        if observed["tests"].keys() != required:
            raise ValueError("executed inventory differs from independently selected required tests")
        if observed["source_inputs"] != expected_sources[component]:
            raise ValueError("test source identity differs from independently selected evidence inputs")
        if execution["behavior_observations"] != behavior_observations(observed, component=component,
                version=own[0]["version"], families=selected_requirements["families"]):
            raise ValueError("retained behavior observations differ from release-specific associations")
    return matrix



def read_bundle(directory):
    """Read one complete retained evidence set; this alone grants no authority."""
    from pathlib import Path
    from guavajam.contracts.encoding import decode,digest,canonical
    root=Path(directory).expanduser().absolute()
    if root.resolve()!=root or not root.is_dir():
        raise ValueError("retained evidence requires a canonical directory")
    def read(name):
        path=root/name
        if path.is_symlink() or not path.is_file():
            raise ValueError("retained evidence is not a regular owned file")
        with path.open("rb") as stream:
            raw=stream.read(16*1024*1024+1)
        return decode(raw,maximum=16*1024*1024),raw
    matrix,_=read("MATRIX.json")
    if (type(matrix) is not dict or matrix.get("schema")!=MATRIX_SCHEMA
            or matrix.get("encoding")!="guavajam.contract-json.v1"
            or matrix.get("qualification_scope")!="isolated-distributions"
            or type(matrix.get("native_observations")) is not dict):
        raise ValueError("unsupported retained matrix evidence")
    native=matrix["native_observations"]
    expected={"MATRIX.json"}|({"CONTRACT.json"} if native else set())
    if {path.name for path in root.iterdir()}!=expected:
        raise ValueError("retained evidence set contains missing or unowned files")
    contract=None
    if native:
        contract,raw=read("CONTRACT.json")
        if (type(native) is not dict or native.keys()!={"sha256","components"}
                or digest(raw)!=native["sha256"]
                or native_observation(contract,matrix["artifacts"])!=native):
            raise ValueError("retained contract differs from the installed native observation")
    return matrix,contract


def artifact_inventory(records):
    """One file identity projection for installed and complete artifact inventories."""
    result={}
    for item in records:
        if item.filename in result:
            raise ValueError("duplicate prepared artifact filename")
        result[item.filename]={"component":item.name,"version":item.version,
                               "format":item.format,"sha256":item.sha256}
    return dict(sorted(result.items()))


def tool_inputs(root):
    """Derive verifier inputs from tracked tools and build policy, never a candidate manifest."""
    return verifier_inputs(root)


def native_observation(payload,inventory):
    """Bind each component's native bytes to its exact isolated observer environment."""
    from workspace import CONTRACT_RENDERER_NAME
    from guavajam.contracts.encoding import canonical,digest
    if (type(payload) is not dict or type(payload.get("components")) is not dict
            or not payload["components"]):
        raise ValueError("native observation requires owned component records")
    wheels={}
    for name,item in inventory.items():
        if item["format"]!="wheel":continue
        if item["component"] in wheels:
            raise ValueError("ambiguous native observation wheel owner")
        wheels[item["component"]]=name
    components={}
    for name,record in payload["components"].items():
        observer=CONTRACT_RENDERER_NAME if name=="guavajam" else name
        if (name not in wheels or observer not in wheels or "guavajam" not in wheels
                or type(record) is not dict or record.keys()!={"version","native"}
                or type(record["native"]) is not list or not record["native"]
                or record["version"]!=inventory[wheels[name]]["version"]):
            raise ValueError("native applicability differs from the prepared component environment")
        selected=[wheels["guavajam"]]
        if observer!="guavajam":selected.append(wheels[observer])
        components[name]={"sha256":digest(canonical(record)),"observer":observer,"installed":selected}
    return {"sha256":digest(canonical(payload)),"components":components}
