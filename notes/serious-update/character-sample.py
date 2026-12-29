L="#3a2430"
def p(d,f,s=L,w=5,x=""): return f'<path d="{d}" fill="{f}" stroke="{s}" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round" {x}/>'
def limb(d,w,f): return p(d,"none",L,w+10)+p(d,"none",f,w)
def hand(parts):  # outline pass then skin pass = one smooth hand
    return "".join(p(d,"none",L,w+9) for d,w in parts)+"".join(p(d,"none","url(#sk)",w) for d,w in parts)
def head(mood):
    s=p("M360 300C340 130 450 100 545 105C680 105 750 190 730 330C725 420 760 470 735 520C690 540 650 500 640 450L420 440C410 500 360 540 320 510C355 450 355 390 360 300Z","url(#hr)")
    s+=p("M385 330C360 305 345 345 362 370C372 388 390 385 395 378Z","url(#sk)")+p("M695 330C720 305 735 345 718 370C708 388 690 385 685 378Z","url(#sk)")
    s+=p("M385 290C385 180 460 160 540 160C630 160 695 190 695 295C698 410 630 485 540 488C450 485 382 410 385 290Z","url(#sk)")
    for x in (432,648): s+=f'<ellipse cx="{x}" cy="392" rx="34" ry="20" fill="#ee7d78" opacity=".35"/>'
    for x,k in ((470,1),(610,-1)):
        if mood=="happy": s+=p(f"M{x-34} 340Q{x} 302 {x+34} 340","none",L,10)
        else:
            ry=46 if mood=="wow" else 40
            s+=f'<ellipse cx="{x}" cy="335" rx="35" ry="{ry}" fill="#fff" stroke="{L}" stroke-width="4"/><circle cx="{x+3}" cy="{340 if mood!="sad" else 350}" r="{20 if mood=="wow" else 25}" fill="url(#ir)"/><circle cx="{x+3}" cy="{340 if mood!="sad" else 350}" r="11" fill="#1c1018"/><circle cx="{x+13}" cy="328" r="9" fill="#fff"/><circle cx="{x-6}" cy="353" r="4" fill="#fff"/>'
            s+=p(f"M{x-38} {322 if mood!='wow' else 312}Q{x} {274 if mood!='wow' else 262} {x+38} {322 if mood!='wow' else 312}","none",L,10)
            if mood=="sad": s+=p(f"M{x-40} {322 if k>0 else 300}Q{x} 290 {x+40} {300 if k>0 else 322}L{x+38} 280L{x-38} 280Z","url(#sk)","none")+p(f"M{x-36} {326 if k>0 else 312}L{x+36} {312 if k>0 else 326}","none",L,8)
    s+=p("M538 372Q552 392 534 396","none","#b9705c",5)
    if mood=="wow": s+='<ellipse cx="540" cy="438" rx="25" ry="31" fill="#6e2436" stroke="#3a2430" stroke-width="5"/>'
    elif mood=="sad": s+=p("M508 448Q540 420 572 448","none",L,7)
    else:
        s+=p("M490 418Q540 432 590 418Q580 472 540 474Q500 472 490 418Z","#7c2a3c")+p("M500 424Q540 436 580 424L575 436Q540 446 505 436Z","#fff","none")+p("M515 462Q540 444 566 461Q542 476 515 462Z","#ee7d82","none")
    s+=p("M380 320C370 200 430 135 545 135C660 135 715 215 702 310C660 290 640 250 628 215C585 270 500 290 430 275C420 300 400 315 380 320Z","url(#hr)")
    s+=p("M430 195Q500 140 590 160","none","#a8603f",12,'opacity=".7"')+p("M628 180l44-22 4 34-32 4 24 26-36 2z","#ff6b6b")
    for x,k in ((470,1),(610,-1)):
        by={"wow":240,"sad":268,"happy":266,"main":266}[mood]
        a,b=(by+14,by-12) if mood=="sad" else (by,by-4)
        if k<0: a,b=b,a
        s+=p(f"M{x-34} {a}Q{x} {by-18} {x+34} {b}","none","#4a2a22",11)
    return s
def g(i,a,b): return f'<linearGradient id="{i}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{a}"/><stop offset="1" stop-color="{b}"/></linearGradient>'
s='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 1600" width="1080" height="1600"><defs>'+g("bg","#fff3dd","#f7c9b0")+g("sk","#ffd9bd","#e9a47f")+g("hr","#7a3f30","#2e1620")+g("sw","#ffd15a","#ee8f1f")+g("jn","#5b7fc4","#2c4479")+g("ir","#8a5230","#3b1d14")+g("bk","#35b8a8","#14766f")+'</defs><rect width="1080" height="1600" fill="url(#bg)"/><circle cx="540" cy="560" r="430" fill="#fff" opacity=".45"/><ellipse cx="545" cy="1192" rx="240" ry="26" fill="#7a4a30" opacity=".22"/>'
s+=limb("M498 820Q475 960 478 1140",76,"url(#jn)")+limb("M590 820Q620 965 632 1135",76,"url(#jn)")
for x,d in ((478,-1),(632,1)):
    s+=p(f"M{x-42} 1125Q{x} 1108 {x+40} 1125Q{x+44+d*34} 1160 {x+30+d*40} 1183Q{x} 1198 {x-30+d*30} 1183Q{x-48+d*14} 1165 {x-42} 1125Z","#e8505b")+p(f"M{x-32+d*30} 1180Q{x+d*30} 1192 {x+32+d*34} 1178","none","#fff",10)
s+=limb("M540 470L540 540",56,"#e7a986")
s+=p("M470 525Q540 560 612 522Q668 545 672 620L652 845Q545 878 432 848L420 625Q420 545 470 525Z","url(#sw)")
s+=p("M476 527Q540 590 606 525","none","#fff1c4",18)+p("M448 815Q545 842 640 813","none","#c96d14",8)+p("M630 640Q650 740 632 830","none","#d67a18",22,'opacity=".45"')
# waving arm
s+=limb("M642 585Q735 660 782 602",60,"url(#sw)")+limb("M782 602L822 480",40,"url(#sk)")
s+=hand([("M824 468L830 440",58),("M806 440Q796 410 795 385",19),("M824 432Q822 397 826 368",20),("M843 434Q850 404 858 379",19),("M856 448Q873 428 885 411",17),("M806 468Q784 458 772 438",20)])
# book and holding arm
s+='<g transform="rotate(-9 455 720)">'+p("M365 630h165q14 0 14 14v180q0 14-14 14h-165z","url(#bk)")+p("M530 640h18v188h-18","#fff8e6")+p("M395 668h100v42h-100z","#fff8e6")+p("M410 689h70","none","#14766f",8)+'</g>'
s+=limb("M448 585Q360 650 372 745",60,"url(#sw)")+limb("M372 750Q385 795 455 780",40,"url(#sk)")
s+=hand([("M455 780L478 772",48),("M476 755L522 748",18),("M482 773L532 768",19),("M480 792L524 789",18),("M470 807L503 807",16)])
s+=head("main")
for i,(m,n) in enumerate((("happy","খুশি"),("sad","মন খারাপ"),("wow","অবাক"))):
    cx=200+i*340
    s+=f'<circle cx="{cx}" cy="1380" r="150" fill="#fff" opacity=".85"/><g transform="translate({cx-540*.6} {1380-310*.6}) scale(.6)">{head(m)}</g><text x="{cx}" y="1575" font-family="Noto Sans Bengali" font-size="40" text-anchor="middle" fill="{L}">{n}</text>'
open("mina.svg","w").write(s+"</svg>")
