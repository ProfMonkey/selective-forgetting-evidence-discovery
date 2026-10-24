"""Optional input decoder hook. Original legacy serialization remains default."""
import json

def triples(text,decoder=None):
 if decoder is not None:return decoder(text)
 try:triple=json.loads(text.rsplit(' | ',1)[1])
 except (TypeError,ValueError,IndexError):return []
 return [triple] if isinstance(triple,list) and len(triple)==3 and all(type(v) is str for v in triple) else []
