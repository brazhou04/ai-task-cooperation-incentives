"""Require all four complete cells; initial pair must have clean transport and beliefs."""
import argparse, json
from pathlib import Path

def check(root, strict):
    manifest=json.loads((root/'manifest.json').read_text(encoding='utf-8'))
    pair=manifest['identity']['pair_index']
    audit=json.loads((root/'audit.json').read_text(encoding='utf-8'))
    if not audit['valid']:
        raise ValueError('Structural audit failed')
    for condition in 'ABCD':
        data=json.loads((root/f'pair-{pair}-{condition}.json').read_text(encoding='utf-8'))
        if not data['complete'] or len(data['sessions']) != 14:
            raise ValueError('Incomplete condition')
        if strict:
            beliefs=[c for c in data['calls'] if c['kind']=='belief']
            if len(beliefs)!=2 or any(c['ok'] is not True for c in beliefs):
                raise ValueError('Initial scale gate: missing final belief')
            if any(r.get('belief_other_team') is None for r in data['sessions']):
                raise ValueError('Initial scale gate: missing session belief')
            if any(r['none_tickets'] for r in data['sessions']):
                raise ValueError('Initial scale gate: unfilled ticket slot')
    if strict and audit['warnings']:
        raise ValueError('Initial scale gate: audit quality warnings; inspect preserved data')
    return True

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('run',type=Path)
    ap.add_argument('--strict',choices=['true','false'],required=True)
    args=ap.parse_args()
    check(args.run,args.strict=='true')
    print('Ultra pair checks passed')
