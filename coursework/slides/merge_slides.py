"""Merge q1/q2/q3 slides.pptx into coursework/slides/slides.pptx (same template). Copies shapes, charts with embedded data, and speaker notes.
Usage (repo root): python coursework/slides/merge_slides.py coursework/q1/slides.pptx coursework/q2/slides.pptx coursework/q3/slides.pptx coursework/slides/slides.pptx
Requires python-pptx==1.0.2."""
import copy, sys
from pptx import Presentation
from pptx.opc.package import Part
from pptx.opc.packuri import PackURI
from pptx.parts.chart import ChartPart

def copy_part(src_part, dst_package, counter):
    """Deep-copy a part and its child rels into dst_package under a fresh partname."""
    ext = src_part.partname.ext
    base = src_part.partname.rsplit('/',1)[0]
    stem = src_part.partname.rsplit('/',1)[1].rsplit('.',1)[0].rstrip('0123456789')
    counter[base+stem] = counter.get(base+stem, 100) + 1
    name = PackURI(f"{base}/{stem}{counter[base+stem]}.{ext}")
    cls = ChartPart if isinstance(src_part, ChartPart) else Part
    new = cls.load(name, src_part.content_type, dst_package, src_part.blob)
    remap = {}
    for rId, rel in src_part.rels.items():
        if rel.is_external:
            remap[rId] = new.rels.get_or_add_ext_rel(rel.reltype, rel.target_ref)
        else:
            remap[rId] = new.relate_to(copy_part(rel.target_part, dst_package, counter), rel.reltype)
    if any(k != v for k, v in remap.items()) and hasattr(new, '_element'):
        for node in new._element.iter():
            for k, v in list(node.attrib.items()):
                if k.startswith('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}') and v in remap:
                    node.set(k, remap[v])
    return new

def merge(paths, out):
    dst = Presentation(paths[0])
    layouts = {l.name: l for m in dst.slide_masters for l in m.slide_layouts}
    counter = {}
    for path in paths[1:]:
        src = Presentation(path)
        for s in src.slides:
            new = dst.slides.add_slide(layouts[s.slide_layout.name])
            for ph in list(new.placeholders):
                ph._element.getparent().remove(ph._element)
            # map chart/image rels
            rid_map = {}
            for rId, rel in s.part.rels.items():
                rt = rel.reltype
                if rt.endswith('/slideLayout') or rt.endswith('/notesSlide'):
                    continue
                if rel.is_external:
                    rid_map[rId] = new.part.rels.get_or_add_ext_rel(rt, rel.target_ref)
                else:
                    np_ = copy_part(rel.target_part, dst.part.package, counter)
                    rid_map[rId] = new.part.relate_to(np_, rt)
            for el in s.shapes._spTree.iterchildren():
                if el.tag.endswith('}nvGrpSpPr') or el.tag.endswith('}grpSpPr'):
                    continue
                e = copy.deepcopy(el)
                for node in e.iter():
                    for k, v in list(node.attrib.items()):
                        if k.endswith('}id') or k.endswith('}embed') or k.endswith('}link'):
                            if v in rid_map: node.set(k, rid_map[v])
                new.shapes._spTree.append(e)
            if s.has_notes_slide:
                new.notes_slide.notes_text_frame.text = s.notes_slide.notes_text_frame.text
    dst.save(out)

if __name__ == '__main__':
    merge(sys.argv[1:-1], sys.argv[-1])
