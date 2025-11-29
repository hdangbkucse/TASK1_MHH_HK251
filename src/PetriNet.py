import numpy as np
import xml.etree.ElementTree as ET
from typing import List, Optional

class PetriNet:
    def __init__(
        self,
        place_ids: List[str],
        trans_ids: List[str],
        place_names: List[Optional[str]],
        trans_names: List[Optional[str]],
        I: np.ndarray,
        O: np.ndarray,
        M0: np.ndarray
    ):
        self.place_ids = place_ids
        self.trans_ids = trans_ids
        self.place_names = place_names
        self.trans_names = trans_names
        self.I = I
        self.O = O
        self.M0 = M0

    @classmethod
    def from_pnml(cls, filename: str) -> "PetriNet":
        """
        Parse PNML file and return PetriNet instance.
        """
        tree = ET.parse(filename)
        root = tree.getroot()

        # Detect namespace
        ns = {}
        if root.tag.startswith('{'):
            ns_uri = root.tag[1:root.tag.index('}')]
            ns = {'pnml': ns_uri}

        # Helper to find with namespace
        def find_with_ns(element, tag):
            if ns:
                return element.find(f"pnml:{tag}", ns)
            return element.find(tag)

        def findall_with_ns(element, tag):
            if ns:
                return element.findall(f"pnml:{tag}", ns)
            return element.findall(tag)

        # Find net element
        net = find_with_ns(root, 'net')
        if net is None:
            net = root

        # Find page (optional)
        page = find_with_ns(net, 'page')
        if page is not None:
            net = page

        # Parse places - GIỮ NGUYÊN INSERTION ORDER
        places = {}
        for place_elem in findall_with_ns(net, 'place'):
            place_id = place_elem.get('id')
            
            # Get name
            name_elem = find_with_ns(place_elem, 'name')
            place_name = None
            if name_elem is not None:
                text_elem = find_with_ns(name_elem, 'text')
                if text_elem is not None:
                    place_name = text_elem.text

            # Get initial marking
            initial_marking = 0
            marking_elem = find_with_ns(place_elem, 'initialMarking')
            if marking_elem is not None:
                text_elem = find_with_ns(marking_elem, 'text')
                if text_elem is not None and text_elem.text:
                    try:
                        initial_marking = int(text_elem.text.strip())
                    except:
                        initial_marking = 0

            places[place_id] = {
                'name': place_name,
                'initial_marking': initial_marking
            }

        # Parse transitions - GIỮ NGUYÊN INSERTION ORDER
        transitions = {}
        for trans_elem in findall_with_ns(net, 'transition'):
            trans_id = trans_elem.get('id')
            
            # Get name
            name_elem = find_with_ns(trans_elem, 'name')
            trans_name = None
            if name_elem is not None:
                text_elem = find_with_ns(name_elem, 'text')
                if text_elem is not None:
                    trans_name = text_elem.text

            transitions[trans_id] = {
                'name': trans_name
            }

        # Parse arcs
        arcs = []
        for arc_elem in findall_with_ns(net, 'arc'):
            arc_id = arc_elem.get('id')
            source = arc_elem.get('source')
            target = arc_elem.get('target')

            # Get inscription (weight)
            inscription = 1
            inscr_elem = find_with_ns(arc_elem, 'inscription')
            if inscr_elem is not None:
                text_elem = find_with_ns(inscr_elem, 'text')
                if text_elem is not None and text_elem.text:
                    try:
                        inscription = int(text_elem.text.strip())
                    except:
                        inscription = 1

            arcs.append({
                'id': arc_id,
                'source': source,
                'target': target,
                'inscription': inscription
            })

        # GIỮ NGUYÊN THỨ TỰ INSERTION ORDER (không sort)
        place_ids = list(places.keys())
        trans_ids = list(transitions.keys())

        place_names = [places[pid]['name'] for pid in place_ids]
        trans_names = [transitions[tid]['name'] for tid in trans_ids]

        n_places = len(place_ids)
        n_trans = len(trans_ids)

        # Create index mappings
        place_to_idx = {pid: i for i, pid in enumerate(place_ids)}
        trans_to_idx = {tid: i for i, tid in enumerate(trans_ids)}

        # ✅ FIXED: Ma trận có kích thước (n_trans, n_places)
        # Hàng = Transitions, Cột = Places
        I = np.zeros((n_trans, n_places), dtype=int)
        O = np.zeros((n_trans, n_places), dtype=int)

        for arc in arcs:
            source = arc['source']
            target = arc['target']
            weight = arc['inscription']

            if source in places and target in transitions:
                # Arc from place to transition (input arc)
                p_idx = place_to_idx[source]
                t_idx = trans_to_idx[target]
                # ✅ FIXED: Gán theo [t_idx][p_idx] vì ma trận là (n_trans, n_places)
                I[t_idx][p_idx] = weight
                
            elif source in transitions and target in places:
                # Arc from transition to place (output arc)
                t_idx = trans_to_idx[source]
                p_idx = place_to_idx[target]
                # ✅ FIXED: Gán theo [t_idx][p_idx] vì ma trận là (n_trans, n_places)
                O[t_idx][p_idx] = weight

        # Initial marking M0
        M0 = np.array([places[pid]['initial_marking'] for pid in place_ids], dtype=int)

        return cls(place_ids, trans_ids, place_names, trans_names, I, O, M0)
    def __str__(self) -> str:
        s = []
        s.append("Places: " + str(self.place_ids))
        s.append("Place names: " + str(self.place_names))
        s.append("\nTransitions: " + str(self.trans_ids))
        s.append("Transition names: " + str(self.trans_names))
        s.append("\nI (input) matrix:")
        s.append(str(self.I))
        s.append("\nO (output) matrix:")
        s.append(str(self.O))
        s.append("\nInitial marking M0:")
        s.append(str(self.M0))
        return "\n".join(s)