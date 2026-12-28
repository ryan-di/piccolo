"""Named theme colors, paper and drawing conventions. Explicit RGB wins in print styles."""
from collections import namedtuple

Profile = namedtuple('Profile','paper ink weight radius colors')
def palette(*pairs):
    return dict(zip('blue green orange red purple gray dark'.split(),
                    (pair.split('/') for pair in pairs), strict=True))

# Keep semantic swatches distinct even when the original hues have similar luminance.
PENCIL = palette('e6e6e6/404040','d4d4d4/343434','b9b9b9/252525','cdcdcd/292929',
                 'dedede/3a3a3a','f3f3f3/494949','292929/292929')

PRINT = {
    'editorial':Profile('f8f6ef','26322b',1.35,2,palette(
        'dee9ea/305360','e2e9db/37553f','f2e4cb/775023','f1dfd8/873e32',
        'eae3ed/654869','ebeae3/4e564e','283a30/283a30')),
    'blueprint':Profile('f3f8fc','163c5c',1.25,0,palette(
        'd8ebfa/125787','d9f1ee/125c59','fff0d0/795017','ffe3dc/943d30',
        'e5e7fa/43568b','e6edf3/405c72','103b61/103b61')),
    'modern':Profile('ffffff','172336',1.65,14,palette(
        'e8f1ff/2554a0','e2f4ef/136453','fff1da/875212','ffebe9/973731',
        'eeeaff/574198','eff2f6/435164','1b2639/1b2639')),
}

def crisp(el, style):
    """Retain the exact geometry and arrow transforms calculated during layout."""
    a = el.attrib
    if 'rotate(' in a.get('transform',''):
        a.pop('stroke-dasharray',None)
        if style=='blueprint':
            a.update(d='M-5 -2L0 0L-5 2', stroke=a['fill'], fill='none')
            a['stroke-width']='.7'
        elif style=='editorial':
            a['d']='M0 0L-4.8 -1.7V1.7Z'
        else:
            a['d']='M0 0L-5 -2.6L-4.2 0L-5 2.6Z'
    elif style=='blueprint':
        a['stroke-linejoin']='miter'
        a['stroke-linecap']='butt'
