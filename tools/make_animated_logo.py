import re,sys
sys.path.insert(0,'.')
from make_logo import text_path,bold,med
CSS='''
.a-sun,.a-moon{transform-box:view-box;transform-origin:60px 98px}
.a-sun{animation:a-sun 20s linear infinite}
.a-moon{transform:rotate(-118deg);animation:a-moon 20s linear infinite}
.a-st{opacity:0;animation:a-st 20s linear infinite}
.a-st circle{animation:a-tw 1.8s ease-in-out infinite alternate}
.a-st circle:nth-child(2n){animation-delay:-.6s}.a-st circle:nth-child(3n){animation-delay:-1.2s}
.a-tint{opacity:0;animation:a-tint 20s linear infinite}
.a-top{animation:a-top 20s linear infinite}.a-bot{animation:a-bot 20s linear infinite}
.a-glint{animation:a-gl 20s linear infinite}
@keyframes a-sun{0%{transform:rotate(-118deg)}46%,100%{transform:rotate(72deg)}}
@keyframes a-moon{0%,50%{transform:rotate(-118deg)}96%,100%{transform:rotate(72deg)}}
@keyframes a-st{0%,48%{opacity:0}58%,88%{opacity:1}96%,100%{opacity:0}}
@keyframes a-tw{from{opacity:.35}to{opacity:1}}
@keyframes a-tint{0%,42%{opacity:0}54%,90%{opacity:.42}100%{opacity:0}}
@keyframes a-gl{0%,44%{stroke:#fff}54%,90%{stroke:#fff6c8}100%{stroke:#fff}}
@keyframes a-top{0%{stop-color:#ffcfb0}8%,36%{stop-color:#bfe7ee}45%{stop-color:#f59a74}55%,90%{stop-color:#0e2344}100%{stop-color:#ffcfb0}}
@keyframes a-bot{0%{stop-color:#ffe9d2}8%,36%{stop-color:#fff3e6}45%{stop-color:#ffd29b}55%,90%{stop-color:#23466a}100%{stop-color:#ffe9d2}}

.a-w1{animation:a-flow 7s linear infinite}.a-w2{animation:a-flow 4.6s linear infinite}.a-w3{animation:a-flow 9s linear infinite}
@keyframes a-flow{from{transform:translateX(0)}to{transform:translateX(66px)}}
.a-sm,.a-sb{transform-box:view-box;animation:a-cap 40s ease-in-out infinite}.a-sm{transform-origin:61px 25px}.a-sb{transform-origin:32px 44px}
.a-mm{animation:a-mm 40s ease-in-out infinite}.a-mb{animation:a-mbk 40s ease-in-out infinite}
.a-snow{opacity:0;animation:a-snw 40s linear infinite}.a-fl{animation:a-fall 3.2s linear infinite}
@keyframes a-cap{0%,18%{transform:scale(0)}38%{transform:scale(1.35)}72%{transform:scale(1.35)}84%{transform:scale(.6)}92%,100%{transform:scale(0)}}
@keyframes a-mm{0%,16%{fill:#2f7d4f}34%,74%{fill:#0d5c63}92%,100%{fill:#2f7d4f}}
@keyframes a-mbk{0%,16%{fill:#73b07e}34%,74%{fill:#6aa7a9}92%,100%{fill:#73b07e}}
@keyframes a-snw{0%,17%{opacity:0}21%,36%{opacity:1}42%,100%{opacity:0}}
@keyframes a-fall{from{transform:translate(0,0)}to{transform:translate(-6px,78px)}}
@media (prefers-reduced-motion:reduce){.a-w1,.a-w2,.a-w3,.a-sm,.a-sb,.a-mm,.a-mb,.a-snow,.a-fl{animation:none!important}}
@media (prefers-reduced-motion:reduce){.a-sun,.a-moon,.a-st,.a-st circle,.a-tint,.a-top,.a-bot,.a-glint{animation:none!important}}
'''
def wave(y,a=5):
    x=-132;d=f'M{x} {y}';up=True
    while x<252:
        dy=-a if up else a;d+=f' C{x+12} {y+dy} {x+22} {y+dy} {x+33} {y}';x+=33;up=not up
    return d+' L252 130 L-132 130Z'
def mark(n,ring='#0b4a55'):
    stars=''.join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="#fff"/>' for x,y,r in [(22,30,1.3),(38,18,1),(50,36,.9),(76,16,1.2),(92,28,1),(100,46,.9),(30,48,.8),(66,12,.9),(84,52,.8),(16,56,.9)])
    return f'''<defs><clipPath id="c{n}"><circle cx="60" cy="60" r="52"/></clipPath>
<linearGradient id="s{n}" x1="0" y1="0" x2="0" y2="1"><stop class="a-top" offset="0" stop-color="#bfe7ee"/><stop class="a-bot" offset="1" stop-color="#fff3e6"/></linearGradient>
<linearGradient id="o{n}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1b8db0"/><stop offset="1" stop-color="#0d5c7a"/></linearGradient>
<radialGradient id="g{n}"><stop offset="0" stop-color="#ffd38a" stop-opacity=".9"/><stop offset="1" stop-color="#ffd38a" stop-opacity="0"/></radialGradient></defs>
<circle cx="60" cy="60" r="58" fill="{ring}"/>
<g clip-path="url(#c{n})">
<rect width="120" height="120" fill="url(#s{n})"/>
<g class="a-st">{stars}</g>
<g class="a-sun"><circle cx="90" cy="26" r="17" fill="url(#g{n})"/><circle cx="90" cy="26" r="10.5" fill="#f26b4f"/></g>
<g class="a-moon"><circle cx="90" cy="26" r="9" fill="#fdf4d7"/><circle <circle cx="86.5" cy="28.5" r="1.6" fill="#e6dab4"/><circle cx="92" cy="30" r="1.1" fill="#e6dab4"/><circle cx="89" cy="22" r="1.2" fill="#e6dab4"/></g>
<path class="a-mb" d="M2 82 L32 44 L56 82Z" fill="#6aa7a9"/><path class="a-sb" d="M32 44 L39 53 L35.5 51.5 L32 55.5 L28.5 51.5 L25.5 53Z" fill="#fff"/>
<path class="a-mm" d="M30 86 L61 25 L94 86Z" fill="#0d5c63"/><path class="a-sm" d="M61 25 L71.5 45.5 L66 42.5 L61.5 48 L56.5 42.5 L50.6 45.5Z" fill="#fff"/><g class="a-snow">{''.join(f'<circle class="a-fl" cx="{x}" cy="{y}" r="{r}" fill="#fff" style="animation-delay:{d}s"/>' for x,y,r,d in [(14,8,1.2,0),(28,2,1,-1.1),(44,10,1.3,-2.2),(58,4,1,-.6),(72,12,1.2,-1.7),(86,6,1,-2.6),(100,9,1.3,-.3),(36,0,1,-2.9),(80,1,1.1,-1.4),(108,3,.9,-2.0)])}</g>
<path class="a-w1" d="{wave(74)}" fill="url(#o{n})"/>
<path class="a-w2" d="{wave(86)}" fill="#5cc8d6"/>
<path class="a-w3" d="{wave(98)}" fill="#2aa5c2"/>
<g class="a-tint" fill="#06162a"><path d="M2 82 L32 44 L56 82Z"/><path d="M30 86 L61 25 L94 86Z"/><path class="a-w1" d="{wave(74)}"/></g>
<path class="a-glint" d="M74 80 h14 M80 92 h10 M40 92 h8" stroke="#fff" stroke-width="2.2" stroke-linecap="round" opacity=".85"/>
</g>'''
if __name__=='__main__':
    icon=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 120" width="512" height="512"><title>Pahaani — animated icon</title><style>{CSS}</style>{mark("i")}</svg>'
    open('Pahaani-icon-animated.svg','w').write(icon)
    wp,ww=text_path('Pahaani',bold,64,136,78,track=-1);tp,tw=text_path('STAY  ·  EAT  ·  SETTLE UP',med,13.5,139,104,track=1.6);W=int(136+max(ww,tw)+12)
    full=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} 124" width="{W*3}" height="372"><title>Pahaani logo — animated</title><style>{CSS}</style><g transform="translate(2 2)">{mark("L")}</g><path d="{wp}" fill="#0f2a33"/><path d="{tp}" fill="#1b8db0"/></svg>'
    open('Pahaani-logo-animated.svg','w').write(full)
    open('anim_parts.py','w').write('CSS='+repr(CSS)+'\nMARK='+repr(mark('${n}'))+'\n')
    print('ok')
