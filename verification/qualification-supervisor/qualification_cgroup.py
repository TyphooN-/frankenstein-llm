"""Exact unit membership from proc cgroup records, never substring evidence."""
import re


def cgroup_has_unit(cgroup: str, unit: str) -> bool:
    """Accept a unit path component only in well-formed v1/v2 records."""
    found = False
    for line in cgroup.removesuffix('\n').split('\n'):
        fields = line.split(':', 2)
        if len(fields) != 3 or not re.fullmatch(r'[0-9]+', fields[0]):
            return False
        hierarchy, controllers, path = fields
        if hierarchy == '0':
            if controllers:
                return False
        elif not re.fullmatch(r'(?:name=)?[A-Za-z0-9_.-]+(?:,(?:name=)?[A-Za-z0-9_.-]+)*', controllers):
            return False
        if not path.startswith('/') or '\x00' in path or '\r' in path:
            return False
        components = path[1:].split('/') if path != '/' else []
        if any(component in ('', '.', '..') for component in components):
            return False
        found = found or unit in components
    return found
