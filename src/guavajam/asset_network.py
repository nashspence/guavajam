"""Operator-owned exceptions for one canonical asset origin's private network."""
import ipaddress
import json
import os
from pathlib import Path
from .asset_policy import AssetError, HOST
from .contracts.asset import OBLIGATIONS


def allowed_networks(host):
    declaration = OBLIGATIONS['asset.network-policy']
    configured = os.environ.get(declaration.parameter('environment_variable'))
    if not configured:
        return ()
    maximum_bytes = declaration.parameter('maximum_policy_bytes')
    path = Path(configured)
    if (not path.is_absolute() or path.is_symlink() or path.resolve() != path
            or not path.is_file() or path.stat().st_size > maximum_bytes
            or path.stat().st_mode & declaration.parameter('forbidden_mode_bits')):
        raise AssetError('asset network policy must be an absolute, operator-controlled file')
    # A checked-out publisher must never provide its own network authority.
    for parent in (Path.cwd(), *Path.cwd().parents):
        if (parent / '.git').exists():
            if path.is_relative_to(parent):
                raise AssetError('asset network authority must be outside the source repository')
            break
    try:
        with path.open('rb') as stream:
            data = stream.read(maximum_bytes + 1)
        if len(data) > maximum_bytes:
            raise ValueError()
        value = json.loads(data.decode('utf-8'))
        origin_field, networks_field = declaration.parameter('fields')
        if not isinstance(value, dict) or set(value) != {origin_field, networks_field}:
            raise ValueError()
        origin = value[origin_field]
        if not isinstance(origin, str) or not origin.startswith('https://') or not HOST.fullmatch(origin[8:]):
            raise ValueError()
        supplied = value[networks_field]
        minimum, maximum = declaration.parameter('network_count_bounds')
        if (not isinstance(supplied, list) or not minimum <= len(supplied) <= maximum
                or any(not isinstance(item, str) for item in supplied)):
            raise ValueError()
        networks = tuple(ipaddress.ip_network(item, strict=True) for item in supplied)
        # Never admit every destination or a metadata/link-local address range.
        for network in networks:
            if (network.prefixlen == 0 or network.is_multicast or network.is_link_local
                    or not all(ipaddress.ip_address(address).is_private
                               for address in (network.network_address, network.broadcast_address))):
                raise ValueError()
    except (OSError, ValueError, TypeError, KeyError):
        raise AssetError('invalid private asset network policy') from None
    return networks if origin == 'https://' + host else ()
