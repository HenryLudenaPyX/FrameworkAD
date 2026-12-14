# import xml.etree.ElementTree as ET
# from typing import Any, Dict, List, Optional
# from middleware.base import BaseCollector
# from middleware.schemas import HostEntity, IngestionPayload, Relation, ServiceEntity


# class NmapCollector(BaseCollector):
#     tool_name = "nmap"

#     def __init__(self, mock_xml: Optional[str] = None):
#         self.mock_xml = mock_xml

#     def collect_raw(self, target: str, options: Optional[Dict[str, Any]] = None) -> str:
#         if self.mock_xml:
#             return self.mock_xml
#         # Aquí iría subprocess.run(["nmap", "-sT", "-sV", "-oX", "-", target], ...)
#         raise NotImplementedError("Ejecución en vivo pendiente; usa mock_xml para pruebas.")

#     def map_to_schema(self, raw_data: str, target: str) -> IngestionPayload:
#         root = ET.fromstring(raw_data)
#         entities: List[Any] = []
#         relations: List[Relation] = []

#         for host_el in root.findall("host"):
#             addr_el = host_el.find("address[@addrtype='ipv4']")
#             if addr_el is None:
#                 continue
#             ip = addr_el.attrib["addr"]

#             # Extraer hostname si Nmap lo resolvió
#             hostname_el = host_el.find("hostnames/hostname")
#             fqdn = hostname_el.attrib.get("name") if hostname_el is not None else None

#             entities.append(HostEntity(ref_id=ip, ips=[ip], fqdn=fqdn))

#             for port_el in host_el.findall("ports/port"):
#                 state_el = port_el.find("state")
#                 if state_el is None or state_el.attrib.get("state") != "open":
#                     continue

#                 port_num = int(port_el.attrib["portid"])
#                 proto = port_el.attrib.get("protocol", "tcp")
#                 svc_el = port_el.find("service")
#                 svc_name = svc_el.attrib.get("name", "unknown") if svc_el is not None else "unknown"
#                 svc_ver = svc_el.attrib.get("version") if svc_el is not None else None

#                 svc_ref = f"{ip}:{port_num}/{proto}"
#                 entities.append(
#                     ServiceEntity(
#                         ref_id=svc_ref,
#                         host_ref=ip,
#                         port=port_num,
#                         protocol=proto,
#                         name=svc_name,
#                         version=svc_ver,
#                         state="open",
#                     )
#                 )
#                 relations.append(
#                     Relation(
#                         source_ref=ip,
#                         target_ref=svc_ref,
#                         relation_type="EXPOSES_SERVICE",
#                     )
#                 )

#         return IngestionPayload(
#             tool=self.tool_name,
#             target=target,
#             entities=entities,
#             relations=relations,
#         )