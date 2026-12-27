import os,random,socket,threading,customtkinter as ctk
from tkinter import filedialog
from PIL import Image
ctk.set_appearance_mode("dark")
win=ctk.CTk();win.title("🎄 LogiTalk • Різдвяний");win.geometry("700x450");win.resizable(False,False)
SERVER_HOST,SERVER_PORT,acc_file="127.0.0.1",8080,"acc.txt"
sock,net_connected,auto_connect,xmas_mode,snow_enabled,bell_enabled=None,False,True,True,True,False
saved_name=saved_pass=saved_img=picked_img=""
cur_user,mode,show_popups="Гість","ask",True
toast_win=toast_after_id=refresh_after_id=verify_modal=quest_modal=None
last_win_xy=None
msg_count=bot_test_step=hints_used=next_quest_slot=0
bot_test_active=bot_verified=False
waiting_quest_slot,quest_done_slots,last_used_prompts,last_riddle_prompts=None,set(),set(),set()
active_quests,active_riddles,refresh_5m_ms=[None,None,None],{},5*60*1000
colors={"Різдвяний":"#d63031","Фіолетовий":"#6c5ce7","Кораловий":"#ff6b6b","Зелений":"#2ecc71"}
quest_pool=[("Склади з літер «К-І-Л-О-Г-А» слово про мислення (1 слово):",["логіка"]),("Вгадай число від 1 до 10, яке йде після 6 (цифрою або словом):",["7","сім"]),("Склади з літер «А-Т-Ч» слово — місце для спілкування (1 слово):",["чат"]),("Скільки днів у звичайному тижні? (цифрою або словом):",["7","сім"]),("Склади з літер «Д-О-К» слово — головний файл програми (1 слово):",["код"]),("Яке слово вийде, якщо прочитати «тІК» навпаки? (1 слово):",["кіт"])]
riddle_pool=[
    ("У кімнаті було 4 свічки, 2 загасили.\nСкільки свічок залишилось?",("4","чотири"),"Підказка: загашені свічки не зникають зі столу."),
    ("Що може подорожувати по світу,\nзалишаючись у кутку? (1 слово)",("марка","поштова марка"),"Підказка: її клеять на конверт."),
    ("Без рук, без ніг, а двері відчиняє.\nХто це? (1 слово)",("вітер","протяг"),"Підказка: це те, чим зазвичай дмухають."),
    ("Що росте догори коренем?\n(1 слово)",("бурулька","сосулька"),"Підказка: зимова прикраса на даху."),
    ("Стоїть у кутку, в хвої вся,\nвогниками сяє. Що це? (1 слово)",("ялинка","йолка"),"Підказка: головне різдвяне дерево."),
    ("Що не можна з'їсти на сніданок\nі на вечерю? (1 слово)",("обід",),"Підказка: інший прийом їжі."),
    ("У зимову ніч без пензля малює\nвізерунки на склі. Хто це? (1 слово)",("мороз",),"Підказка: холодний художник."),
    ("Скільки місяців у році мають 28 днів?\n(цифрою або словом)",("12","дванадцять"),"Підказка: усі місяці мають щонайменше 28 днів."),
    ("Що стає мокрішим, коли ним витирають?\n(1 слово)",("рушник",),"Підказка: висить у ванній."),
]
if os.path.exists(acc_file):
    d=open(acc_file,"r",encoding="utf-8").read().splitlines()
    if len(d)>=2:saved_name,saved_pass=d[0],d[1]
    if len(d)>=3:saved_img=d[2]
def pick_random_quest(exclude=None):
    ch=[q for q in quest_pool if q[0] not in(exclude or set())]or list(quest_pool)
    p,a=random.choice(ch);return{"prompt":p,"answers":a}
def pick_verify_riddles():
    global active_riddles,last_riddle_prompts
    icons=("❄️","🎁","🔔")
    ch=[r for r in riddle_pool if r[0] not in last_riddle_prompts]
    if len(ch)<3:ch=list(riddle_pool)
    picked=random.sample(ch,3)
    active_riddles={i+1:(f"{icons[i]} Загадка {i+1} з 3",picked[i][0],picked[i][1],picked[i][2])for i in range(3)}
    last_riddle_prompts={r[0]for r in picked}
def reload_all_3_quests(auto_reload=False):
    global active_quests,last_used_prompts,refresh_after_id,quest_done_slots,waiting_quest_slot
    used,new_q=set(),[]
    for _ in range(3):q=pick_random_quest(used|last_used_prompts);new_q.append(q);used.add(q["prompt"])
    active_quests,last_used_prompts=new_q,used;quest_done_slots.clear();waiting_quest_slot=0
    if auto_reload:
        add_msg("🎄 Система","Минуло 5 хвилин! Усі 3 інтерактивні завдання перезавантажено на нові випадкові.",True)
        if quest_modal and quest_modal.winfo_exists():render_quest_modal()
    if refresh_after_id:win.after_cancel(refresh_after_id)
    refresh_after_id=win.after(refresh_5m_ms,lambda:reload_all_3_quests(True))
def set_main_locked(locked):
    st="disabled"if locked else"normal"
    for w in(btn_gear,btn_connect,msg_inp,btn_send,btn_ping,btn_quest,btn_yes,btn_no,btn_pic,btn_go,btn_back,btn_out,n_inp,p1_inp,p2_inp,theme_sw,popup_sw,auto_sw,xmas_sw,snow_sw,bell_sw,font_opt,color_opt,btn_clear,btn_copy):
        if w and w.winfo_exists():w.configure(state=st)
    if btn_start_verify and btn_start_verify.winfo_exists():btn_start_verify.configure(state="normal")
    if not locked:
        win.focus_force();msg_inp.configure(state="normal");btn_send.configure(state="normal");msg_inp.focus_set()
def show_toast(sender,text):
    global toast_win,toast_after_id
    if not show_popups or bot_test_active:return
    win.update_idletasks()
    if toast_after_id:win.after_cancel(toast_after_id)
    if not toast_win or not toast_win.winfo_exists():
        toast_win=ctk.CTkToplevel(win);toast_win.overrideredirect(True);toast_win.transient(win);toast_win.configure(fg_color="#1f2d27",border_width=1,border_color="#2ecc71")
        toast_win.t_user=ctk.CTkLabel(toast_win,text="",font=("Arial",12,"bold"),text_color="#ff7675",anchor="w");toast_win.t_user.pack(fill="x",padx=10,pady=(6,0))
        toast_win.t_body=ctk.CTkLabel(toast_win,text="",font=("Arial",12),wraplength=210,justify="left",anchor="w");toast_win.t_body.pack(fill="x",padx=10,pady=(2,8))
    toast_win.t_user.configure(text=f"❄️ Нове повідомлення • {sender}");toast_win.t_body.configure(text=text)
    toast_win.geometry(f"230x68+{win.winfo_x()+win.winfo_width()-245}+{win.winfo_y()+12}");toast_win.deiconify()
    toast_after_id=win.after(2800,hide_toast)
def hide_toast():
    global toast_after_id;toast_after_id=None
    if toast_win and toast_win.winfo_exists():toast_win.withdraw()
def change_popups():global show_popups;show_popups=popup_sw.get()==1
def change_auto_net():global auto_connect;auto_connect=auto_sw.get()==1
def apply_xmas_theme():
    global xmas_mode;xmas_mode=xmas_sw.get()==1
    win.configure(fg_color="#14231d"if xmas_mode else None)
    menu.configure(fg_color="#111d18"if xmas_mode else"#181826",border_color="#2ecc71"if xmas_mode else"#2d2d44")
    chat.configure(border_color="#2ecc71"if xmas_mode else"#2e2e46")
    if"btn_send"in globals():btn_send.configure(fg_color="#d63031"if xmas_mode else colors[color_opt.get()])
def sync_modals_with_win(event=None):
    global last_win_xy
    x,y=win.winfo_x(),win.winfo_y()
    if last_win_xy is None:last_win_xy=(x,y);return
    dx,dy=x-last_win_xy[0],y-last_win_xy[1]
    if dx==0 and dy==0:return
    last_win_xy=(x,y)
    for m in(verify_modal,quest_modal):
        if m and m.winfo_exists():
            mx,my=m.winfo_x(),m.winfo_y()
            m.geometry(f"+{mx+dx}+{my+dy}")
    if toast_win and toast_win.winfo_exists()and toast_win.state()!="withdrawn":
        toast_win.geometry(f"+{x+win.winfo_width()-245}+{y+12}")
win.bind("<Configure>",sync_modals_with_win)
menu_open=False
menu=ctk.CTkFrame(win,width=196,height=450,corner_radius=0,fg_color="#111d18",border_width=1,border_color="#2ecc71")
lbl_top=ctk.CTkLabel(menu,text="",font=("Arial",13,"bold"))
ava_lbl=ctk.CTkLabel(menu,text="🎄",width=50,height=50,fg_color="#22362d",corner_radius=8)
n_inp=ctk.CTkEntry(menu,width=164,height=24,placeholder_text="нікнейм...")
p1_inp=ctk.CTkEntry(menu,width=164,height=24,placeholder_text="пароль...",show="*")
p2_inp=ctk.CTkEntry(menu,width=164,height=24,placeholder_text="ще раз пароль...",show="*")
err_lbl=ctk.CTkLabel(menu,text="",font=("Arial",11),wraplength=176)
lbl_set=ctk.CTkLabel(menu,text="🎅 Налаштування:",font=("Arial",12,"bold"),text_color="#ff7675")
lbl_net_st=ctk.CTkLabel(menu,text="Мережа: офлайн",font=("Arial",10),text_color="#ff6b6b")
theme_sw=ctk.CTkSwitch(menu,text="Світла тема",font=("Arial",10),command=lambda:ctk.set_appearance_mode("light"if theme_sw.get()==1 else"dark"))
xmas_sw=ctk.CTkSwitch(menu,text="Різдвяний стиль",font=("Arial",10),command=apply_xmas_theme);xmas_sw.select()
snow_sw=ctk.CTkSwitch(menu,text="Сніжинки в чаті",font=("Arial",10),command=lambda:globals().__setitem__("snow_enabled",snow_sw.get()==1));snow_sw.select()
bell_sw=ctk.CTkSwitch(menu,text="Дзвіночок 🔕/🔔",font=("Arial",10),command=lambda:globals().__setitem__("bell_enabled",bell_sw.get()==1))
popup_sw=ctk.CTkSwitch(menu,text="Сплив. вікно",font=("Arial",10),command=change_popups);popup_sw.select()
auto_sw=ctk.CTkSwitch(menu,text="Авто-мережа",font=("Arial",10),command=change_auto_net);auto_sw.select()
lbl_font=ctk.CTkLabel(menu,text="Шрифт чату:",font=("Arial",10),anchor="w")
font_opt=ctk.CTkOptionMenu(menu,values=["12","14","16"],width=164,height=21,command=lambda v:chat.configure(font=("Arial",int(v))));font_opt.set("14")
lbl_color=ctk.CTkLabel(menu,text="Колір кнопки:",font=("Arial",10),anchor="w")
color_opt=ctk.CTkOptionMenu(menu,values=list(colors.keys()),width=164,height=21,command=lambda v:btn_send.configure(fg_color=colors[v]));color_opt.set("Різдвяний")
def clear_chat():
    global msg_count;msg_count=0;lbl_cnt.configure(text="❄️ Повідомлень: 0")
    chat.configure(state="normal");chat.delete("1.0","end");chat.configure(state="disabled")
def copy_chat():
    txt=chat.get("1.0","end").strip();win.clipboard_clear();win.clipboard_append(txt);add_msg("🎄 Система","Чат скопійовано в буфер.",False)
btn_copy=ctk.CTkButton(menu,text="📋 Копіювати чат",width=164,height=22,fg_color="#22362d",font=("Arial",10),command=copy_chat)
btn_clear=ctk.CTkButton(menu,text="🧹 Очистити чат",width=164,height=22,fg_color="#2e2e46",font=("Arial",10),command=clear_chat)
def show_pic(path):
    if path and os.path.exists(path):im=ctk.CTkImage(Image.open(path),size=(50,50));ava_lbl.configure(image=im,text="");ava_lbl.image=im
    else:ava_lbl.configure(image=None,text="🎄")
def pick_pic():
    global picked_img;p=filedialog.askopenfilename(filetypes=[("Картинки","*.png *.jpg *.jpeg")])
    if p:picked_img=p;show_pic(p)
def set_mode(m):global mode;mode=m;refresh_m()
def save_acc():
    global saved_name,saved_pass,saved_img,cur_user,mode
    u,p1,p2=n_inp.get().strip(),p1_inp.get(),p2_inp.get()
    if not u or not p1 or not p2:err_lbl.configure(text="заповни все!",text_color="#ff6b6b");return
    if p1!=p2:err_lbl.configure(text="паролі різні!",text_color="#ff6b6b");return
    open(acc_file,"w",encoding="utf-8").write(f"{u}\n{p1}\n{picked_img}")
    saved_name,saved_pass,saved_img,cur_user,mode=u,p1,picked_img,u,"done"
    add_msg("🎄 Система",f"Акаунт створено! З Різдвом, {cur_user}!",False);toggle_menu()
def enter_acc():
    global cur_user,mode;u,p=n_inp.get().strip(),p1_inp.get()
    if u==saved_name and p==saved_pass and u:cur_user,mode=saved_name,"done";add_msg("🎄 Система",f"Увійшов як {cur_user}.",False);toggle_menu()
    else:err_lbl.configure(text="невірний нік або пароль!",text_color="#ff6b6b")
def logout():global cur_user;cur_user="Гість";add_msg("🎄 Система","Ви вийшли з акаунта.",False);set_mode("ask")
btn_yes=ctk.CTkButton(menu,text="Є акаунт",width=164,height=23,fg_color="#2ecc71",text_color="#111",command=lambda:set_mode("login"))
btn_no=ctk.CTkButton(menu,text="Нема акаунту",width=164,height=23,fg_color="#d63031",command=lambda:set_mode("reg"))
btn_pic=ctk.CTkButton(menu,text="Обрати фото",width=164,height=21,fg_color="#22362d",command=pick_pic)
btn_go=ctk.CTkButton(menu,text="",width=164,height=23,fg_color="#d63031")
btn_back=ctk.CTkButton(menu,text="Назад",width=164,height=21,fg_color="#22362d",command=lambda:set_mode("ask"))
btn_out=ctk.CTkButton(menu,text="Вийти",width=164,height=21,fg_color="#22362d",command=logout)
menu_widgets=(lbl_top,ava_lbl,btn_yes,btn_no,btn_pic,n_inp,p1_inp,p2_inp,btn_go,btn_back,btn_out,err_lbl,lbl_set,lbl_net_st,theme_sw,xmas_sw,snow_sw,bell_sw,popup_sw,auto_sw,lbl_font,font_opt,lbl_color,color_opt,btn_copy,btn_clear)
def refresh_m():
    for w in menu_widgets:w.pack_forget()
    for e in(n_inp,p1_inp,p2_inp):e.delete(0,"end")
    err_lbl.configure(text="");lbl_top.pack(pady=(44,1))
    if mode=="ask":lbl_top.configure(text="🎄 Є акаунт?");btn_yes.pack(pady=1);btn_no.pack(pady=1)
    elif mode=="login":
        lbl_top.configure(text="Вхід");n_inp.pack(pady=1);p1_inp.pack(pady=1)
        btn_go.configure(text="Увійти",fg_color="#2ecc71",text_color="#111",command=enter_acc);btn_go.pack(pady=1);btn_back.pack(pady=1)
    elif mode=="reg":
        lbl_top.configure(text="Новий акаунт");show_pic(picked_img);ava_lbl.pack(pady=1);btn_pic.pack(pady=1)
        n_inp.pack(pady=1);p1_inp.pack(pady=1);p2_inp.pack(pady=1)
        btn_go.configure(text="Зберегти",fg_color="#d63031",command=save_acc);btn_go.pack(pady=1);btn_back.pack(pady=1)
    else:lbl_top.configure(text=f"🎅 {cur_user}");show_pic(saved_img);ava_lbl.pack(pady=1);btn_out.pack(pady=1)
    for w,pad in((err_lbl,0),(lbl_set,(2,0)),(lbl_net_st,(0,1)),(theme_sw,0),(xmas_sw,0),(snow_sw,0),(bell_sw,0),(popup_sw,0),(auto_sw,0),(lbl_font,(1,0)),(font_opt,0),(lbl_color,(1,0)),(color_opt,0),(btn_copy,(3,1)),(btn_clear,(1,1))):w.pack(pady=pad)
def toggle_menu():
    global menu_open
    if bot_test_active:return
    menu_open=not menu_open
    if menu_open:
        refresh_m();menu.place(x=0,y=0);menu.lift();btn_gear.lift()
        if not bot_verified:trigger_mandatory_verify()
    else:menu.place_forget()
gear=ctk.CTkImage(Image.open("setting.png"),size=(22,22))if os.path.exists("setting.png")else None
btn_gear=ctk.CTkButton(win,image=gear,text=""if gear else"🎄",width=34,height=34,fg_color="#1f3a2e",hover_color="#2c5241",command=toggle_menu);btn_gear.place(x=10,y=10)
lbl_cnt=ctk.CTkLabel(win,text="❄️ Повідомлень: 0",font=("Arial",11,"bold"),text_color="#ff7675");lbl_cnt.place(x=565,y=2)
chat=ctk.CTkTextbox(win,width=610,height=345,corner_radius=12,border_width=1,border_color="#2ecc71",font=("Arial",14),state="disabled");chat.place(x=65,y=24)
def update_verify_question():
    if verify_modal and verify_modal.winfo_exists()and bot_test_step in active_riddles:
        verify_modal.ans_inp.delete(0,"end");verify_modal.err.configure(text="",text_color="#ff6b6b")
        verify_modal.lbl_step.configure(text=active_riddles[bot_test_step][0]);verify_modal.lbl_q.configure(text=active_riddles[bot_test_step][1])
def give_hint():
    global hints_used
    if verify_modal and verify_modal.winfo_exists()and bot_test_step in active_riddles:
        hints_used+=1;verify_modal.lbl_hint_cnt.configure(text=f"Підказок використано: {hints_used}")
        verify_modal.err.configure(text=active_riddles[bot_test_step][3],text_color="#feca57")
def check_verify_answer(event=None):
    global bot_test_active,bot_test_step,bot_verified,verify_modal
    if not verify_modal or not verify_modal.winfo_exists():return
    ans=verify_modal.ans_inp.get().strip().lower()
    if not ans:verify_modal.err.configure(text="Введи відповідь!",text_color="#ff6b6b");return
    if ans in active_riddles[bot_test_step][2]:
        if bot_test_step<3:bot_test_step+=1;update_verify_question()
        else:
            bot_test_active=bot_test_step=0;bot_verified=True
            m=verify_modal;verify_modal=None
            if m and m.winfo_exists():m.destroy()
            set_main_locked(False)
            add_msg("🎄 Система",f"Усі 3 загадки розгадано! Підказок: {hints_used}. Доступ відкрито!",False)
    else:verify_modal.err.configure(text="Невірно! Спробуй ще або натисни «Підказка».",text_color="#ff6b6b")
def open_verify_center():
    global bot_test_active,bot_test_step,hints_used,verify_modal,last_win_xy
    hide_toast();pick_verify_riddles();bot_test_active=bot_test_step=1;hints_used=0;win.update_idletasks()
    last_win_xy=(win.winfo_x(),win.winfo_y())
    if verify_modal and verify_modal.winfo_exists():verify_modal.destroy()
    verify_modal=ctk.CTkToplevel(win);verify_modal.title("🎄 Перевірка на бота");verify_modal.overrideredirect(True);verify_modal.transient(win)
    verify_modal.configure(fg_color="#162620",border_width=2,border_color="#2ecc71")
    w,h=400,240;verify_modal.geometry(f"{w}x{h}+{win.winfo_x()+(win.winfo_width()-w)//2}+{win.winfo_y()+(win.winfo_height()-h)//2}")
    verify_modal.lbl_step=ctk.CTkLabel(verify_modal,text="",font=("Arial",12,"bold"),text_color="#ff7675");verify_modal.lbl_step.pack(pady=(12,2))
    verify_modal.lbl_hint_cnt=ctk.CTkLabel(verify_modal,text="Підказок використано: 0",font=("Arial",10),text_color="#aaa");verify_modal.lbl_hint_cnt.pack(pady=(0,4))
    verify_modal.lbl_q=ctk.CTkLabel(verify_modal,text="",font=("Arial",13),justify="center");verify_modal.lbl_q.pack(pady=4)
    verify_modal.ans_inp=ctk.CTkEntry(verify_modal,width=270,height=32,placeholder_text="Введи відповідь...");verify_modal.ans_inp.pack(pady=6)
    verify_modal.ans_inp.bind("<Return>",check_verify_answer)
    verify_modal.err=ctk.CTkLabel(verify_modal,text="",font=("Arial",11),text_color="#ff6b6b",wraplength=360);verify_modal.err.pack(pady=2)
    btns=ctk.CTkFrame(verify_modal,fg_color="transparent");btns.pack(pady=(4,10))
    ctk.CTkButton(btns,text="❄️ Підказка",width=100,height=32,fg_color="#22362d",command=give_hint).pack(side="left",padx=6)
    ctk.CTkButton(btns,text="🎁 Пройти перевірку",width=165,height=32,fg_color="#d63031",command=check_verify_answer).pack(side="left",padx=6)
    update_verify_question()
    if "msg_inp"in globals():set_main_locked(True)
    verify_modal.focus_force();verify_modal.ans_inp.focus_set()
def trigger_mandatory_verify():add_msg("🎄 Система","ОБОВ'ЯЗКОВО ПРОЙДІТЬ ПЕРЕВІРКУ на бота (3 загадки), щоб продовжити!",False);open_verify_center()
def select_quest_slot(slot):
    global waiting_quest_slot
    if slot in quest_done_slots:
        if quest_modal and quest_modal.winfo_exists():quest_modal.fb.configure(text=f"Завдання {slot+1}/3 уже зараховано!",text_color="#2ecc71")
        return
    waiting_quest_slot=slot;render_quest_modal()
    if quest_modal and quest_modal.winfo_exists():quest_modal.fb.configure(text=f"Обрано завдання {slot+1}/3 — введи відповідь нижче.",text_color="#ff7675");quest_modal.ans_inp.focus_set()
def render_quest_modal():
    if not quest_modal or not quest_modal.winfo_exists():return
    for c in quest_modal.body.winfo_children():c.destroy()
    quest_modal.lbl_progress.configure(text=f"🎁 Виконано завдань: {len(quest_done_slots)}/3 • Оновлення що 5 хв")
    for i in range(3):
        q=active_quests[i]or{"prompt":"Очікує...","answers":[]};cur,done=waiting_quest_slot==i,i in quest_done_slots
        card=ctk.CTkFrame(quest_modal.body,fg_color="#22362d"if cur else"#162620",border_width=2 if cur else 1,border_color="#2ecc71"if done else("#d63031"if cur else"#2c5241"),corner_radius=10);card.pack(fill="x",padx=10,pady=4)
        row=ctk.CTkFrame(card,fg_color="transparent");row.pack(fill="x",padx=10,pady=(6,2))
        ctk.CTkLabel(row,text=f"🎄 Завдання {i+1}/3",font=("Arial",12,"bold"),text_color="#fff").pack(side="left")
        st_txt,st_col=("✅ Виконано","#2ecc71")if done else(("🎯 Активне","#ff7675")if cur else("❄️ Натисни, щоб обрати","#aaa"))
        ctk.CTkLabel(row,text=st_txt,font=("Arial",11,"bold"),text_color=st_col).pack(side="right")
        lbl_p=ctk.CTkLabel(card,text=q["prompt"],font=("Arial",12),wraplength=390,justify="left",anchor="w");lbl_p.pack(fill="x",padx=10,pady=(0,6))
        for w in(card,row,lbl_p):w.bind("<Button-1>",lambda e,idx=i:select_quest_slot(idx))
def send_net(msg):
    if net_connected and sock:
        try:sock.sendall(msg.encode("utf-8"))
        except Exception:pass
def reroll_current_quest():
    global waiting_quest_slot,last_used_prompts
    if bot_test_active:return
    slot=0 if waiting_quest_slot is None else waiting_quest_slot;quest_done_slots.discard(slot)
    prev_p=active_quests[slot]["prompt"]if active_quests[slot]else""
    blocked={active_quests[i]["prompt"]for i in range(3)if i!=slot and active_quests[i]}|last_used_prompts|({prev_p}if prev_p else set())
    q=pick_random_quest(blocked);active_quests[slot]=q;last_used_prompts.add(q["prompt"]);waiting_quest_slot=slot;open_quest_window();render_quest_modal()
    if quest_modal and quest_modal.winfo_exists():quest_modal.fb.configure(text=f"Нове рандомне для слота {slot+1}/3!",text_color="#ff7675")
    add_msg(f"🎄 Завдання {slot+1}/3",f"{q['prompt']} (Оновлення всіх 3 завдань — кожні 5 хв)",True)
def submit_quest_from_modal(event=None):
    global waiting_quest_slot
    if not quest_modal or not quest_modal.winfo_exists():return
    txt=quest_modal.ans_inp.get().strip()
    if not txt:quest_modal.fb.configure(text="Введи відповідь!",text_color="#ff6b6b");return
    slot=0 if waiting_quest_slot is None else waiting_quest_slot
    if slot in quest_done_slots:quest_modal.fb.configure(text=f"Завдання {slot+1}/3 уже зараховано! Обери інше.",text_color="#2ecc71");return
    q=active_quests[slot];slot_num=slot+1;add_msg(cur_user,txt,True);send_net(f"{cur_user}: {txt}");quest_modal.ans_inp.delete(0,"end")
    if q and txt.lower()in q["answers"]:
        quest_done_slots.add(slot);next_free=next((i for i in range(3)if i not in quest_done_slots),None);waiting_quest_slot=next_free
        done_msg="Усі 3/3 завдання зараховано!"if next_free is None else f"Завдання {slot_num}/3 зараховано! Обрано {next_free+1}/3."
        quest_modal.fb.configure(text=done_msg,text_color="#2ecc71");add_msg("🎄 Система",f"Завдання {slot_num}/3 виконано! Чудова робота!",False)
    else:
        ans_hint=q["answers"][0]if q else""
        quest_modal.fb.configure(text=f"Майже! Відповідь: «{ans_hint}». Натисни «Нове рандомне».",text_color="#feca57")
        add_msg("🎄 Система",f"Не зовсім так для завдання {slot_num}/3 (підказка: «{ans_hint}»). Тисни «Завдання» далі!",False)
    render_quest_modal()
def open_quest_window():
    global quest_modal,last_win_xy
    if bot_test_active:return
    win.update_idletasks();last_win_xy=(win.winfo_x(),win.winfo_y())
    if quest_modal and quest_modal.winfo_exists():quest_modal.lift();render_quest_modal();return
    quest_modal=ctk.CTkToplevel(win);quest_modal.title("🎄 Інтерактивні завдання LogiTalk");quest_modal.transient(win);quest_modal.configure(fg_color="#14231d")
    w,h=440,390;quest_modal.geometry(f"{w}x{h}+{win.winfo_x()+(win.winfo_width()-w)//2}+{win.winfo_y()+(win.winfo_height()-h)//2}")
    hdr=ctk.CTkFrame(quest_modal,fg_color="#1f3a2e",corner_radius=0);hdr.pack(fill="x")
    ctk.CTkLabel(hdr,text="✨ 🎄 Інтерактивні завдання (3 слоти)",font=("Arial",14,"bold"),text_color="#ff7675").pack(side="left",padx=12,pady=8)
    ctk.CTkButton(hdr,text="✕",width=28,height=24,fg_color="#d63031",command=quest_modal.destroy).pack(side="right",padx=10,pady=8)
    quest_modal.lbl_progress=ctk.CTkLabel(quest_modal,text="",font=("Arial",11),text_color="#ccc");quest_modal.lbl_progress.pack(pady=(6,2))
    quest_modal.body=ctk.CTkScrollableFrame(quest_modal,width=410,height=205,fg_color="transparent");quest_modal.body.pack(padx=10,pady=2)
    quest_modal.ans_inp=ctk.CTkEntry(quest_modal,width=400,height=32,placeholder_text="Введи відповідь на активне завдання...");quest_modal.ans_inp.pack(pady=(6,4))
    quest_modal.ans_inp.bind("<Return>",submit_quest_from_modal)
    quest_modal.fb=ctk.CTkLabel(quest_modal,text="",font=("Arial",11),wraplength=400);quest_modal.fb.pack(pady=1)
    bar=ctk.CTkFrame(quest_modal,fg_color="transparent");bar.pack(pady=(4,10))
    ctk.CTkButton(bar,text="🎲 Нове рандомне",width=135,height=30,fg_color="#22362d",command=reroll_current_quest).pack(side="left",padx=5)
    ctk.CTkButton(bar,text="🎁 Відповісти",width=135,height=30,fg_color="#d63031",command=submit_quest_from_modal).pack(side="left",padx=5)
    render_quest_modal()
def start_next_quest():
    global next_quest_slot,waiting_quest_slot,last_used_prompts
    if bot_test_active:return
    if quest_modal and quest_modal.winfo_exists():open_quest_window();return
    slot=next_quest_slot;next_quest_slot=(next_quest_slot+1)%3;quest_done_slots.discard(slot)
    q=pick_random_quest({active_quests[i]["prompt"]for i in range(3)if i!=slot and active_quests[i]}|last_used_prompts)
    active_quests[slot]=q;last_used_prompts.add(q["prompt"]);waiting_quest_slot=slot;open_quest_window();render_quest_modal()
    if quest_modal and quest_modal.winfo_exists():quest_modal.fb.configure(text=f"Запущено завдання {slot+1}/3 — введи відповідь нижче або в чаті.",text_color="#ff7675")
    add_msg(f"🎄 Завдання {slot+1}/3",f"{q['prompt']} (Оновлення всіх 3 завдань — кожні 5 хв)",True)
def add_msg(sender,text,notify=True,sound=True):
    global msg_count;msg_count+=1;lbl_cnt.configure(text=f"❄️ Повідомлень: {msg_count}")
    badge=" [ЛЮДИНА]"if(sender==cur_user and bot_verified)else""
    snow=" ❄️"if(snow_enabled and xmas_mode)else""
    chat.configure(state="normal");chat.insert("end",f"[{sender}{badge}]: {text}{snow}\n");chat.configure(state="disabled");chat.see("end")
    if bell_enabled and notify and sound:win.bell()
    if notify:show_toast(sender,text)
def receive_from_server():
    global net_connected,sock
    while True:
        try:
            data=sock.recv(4096)
            if not data:break
            raw=data.decode("utf-8",errors="ignore").strip()
            if raw:sn,st=raw.split(": ",1)if": "in raw else("Мережа",raw);win.after(0,lambda a=sn,b=st:add_msg(a,b,True,False))
        except Exception:break
    net_connected=False;win.after(0,lambda:lbl_net_st.configure(text="Мережа: офлайн",text_color="#ff6b6b"))
    if sock:
        try:sock.close()
        except Exception:pass
        sock=None
    win.after(0,lambda:add_msg("🎄 Система","Від'єднано від сервера.",False,False))
def connect_to_server(is_auto=False):
    global sock,net_connected
    if net_connected or(is_auto and not auto_connect):return
    try:
        s=socket.socket(socket.AF_INET,socket.SOCK_STREAM);s.connect((SERVER_HOST,SERVER_PORT))
        sock,net_connected=s,True;lbl_net_st.configure(text="Мережа: онлайн",text_color="#2ecc71")
        add_msg("🎄 Система",f"Підключено до сервера {SERVER_HOST}:{SERVER_PORT}!",False)
        threading.Thread(target=receive_from_server,daemon=True).start()
    except Exception:
        net_connected=False;lbl_net_st.configure(text="Мережа: офлайн",text_color="#ff6b6b")
        add_msg("🎄 Система",f"Сервер {SERVER_HOST}:{SERVER_PORT} не запущений (працює локально).",False)
btn_connect=ctk.CTkButton(win,text="❄️ Мережа",width=76,height=24,fg_color="#2ecc71",text_color="#111",font=("Arial",11,"bold"),command=connect_to_server);btn_connect.place(x=166,y=0)
btn_quest=ctk.CTkButton(win,text="🎁 Завдання",width=95,height=24,fg_color="#1f3a2e",border_width=1,border_color="#2ecc71",font=("Arial",11),command=start_next_quest);btn_quest.place(x=248,y=0)
btn_start_verify=ctk.CTkButton(win,text="🔔 Перевірка",width=115,height=24,fg_color="#d63031",font=("Arial",11,"bold"),command=trigger_mandatory_verify);btn_start_verify.place(x=350,y=0)
btn_ping=ctk.CTkButton(win,text="🎅 Тест бота",width=92,height=24,fg_color="#22362d",font=("Arial",11),command=trigger_mandatory_verify);btn_ping.place(x=472,y=0)
for s,t in(("🎄 Система","З Різдвом у LogiTalk! Тисни «Мережа» для підключення."),("Олена","Всім привіт! Зі святами!"),("Макс","Привіт, Олено! Чат працює.")):add_msg(s,t,False)
reload_all_3_quests(False);win.after(150,lambda:connect_to_server(True));win.after(100,trigger_mandatory_verify)
msg_inp=ctk.CTkEntry(win,width=500,height=38,corner_radius=10,placeholder_text="Напиши різдвяне повідомлення або відповідь...");msg_inp.place(x=65,y=390)
def send(event=None):
    global waiting_quest_slot
    if bot_test_active:return
    txt=msg_inp.get().strip()
    if not txt:return
    add_msg(cur_user,txt,True);send_net(f"{cur_user}: {txt}");msg_inp.delete(0,"end")
    if waiting_quest_slot is not None and waiting_quest_slot not in quest_done_slots:
        slot,q=waiting_quest_slot,active_quests[waiting_quest_slot];slot_num=slot+1
        if q and txt.lower()in q["answers"]:
            quest_done_slots.add(slot);waiting_quest_slot=next((i for i in range(3)if i not in quest_done_slots),None)
            add_msg("🎄 Система",f"Завдання {slot_num}/3 виконано! Чудова робота!",False)
        else:
            ans_hint=q["answers"][0]if q else""
            add_msg("🎄 Система",f"Не зовсім так для завдання {slot_num}/3 (підказка: «{ans_hint}»). Тисни «Завдання» далі!",False)
        if quest_modal and quest_modal.winfo_exists():render_quest_modal()
    elif txt.lower()in("тест","бот","bot","перевірка"):win.after(200,trigger_mandatory_verify)
msg_inp.bind("<Return>",send)
btn_send=ctk.CTkButton(win,text="🎁 Надіслати",width=100,height=38,corner_radius=10,fg_color="#d63031",command=send);btn_send.place(x=575,y=390)
apply_xmas_theme()
win.mainloop()