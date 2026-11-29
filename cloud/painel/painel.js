(() => {
  const $ = id => document.getElementById(id);
  let sb, session, api, editingId = null;
  const say = t => $("message").textContent = t;
  const cfg = () => ({url:$("surl").value.trim(),key:$("skey").value.trim(),api:$("api").value.trim().replace(/\/$/,"")});
  function show(id){["config","login","app"].forEach(x=>$(x).classList.toggle("hidden",x!==id));}
  async function init(){
    const c=JSON.parse(localStorage.getItem("sariema-cloud-config")||"null");
    if(!c){show("config");return;}
    $("surl").value=c.url;$("skey").value=c.key;$("api").value=c.api;
    if(!window.supabase){say("Não foi possível carregar a biblioteca de autenticação.");show("config");return;}
    sb=window.supabase.createClient(c.url,c.key);api=c.api;
    const {data}=await sb.auth.getSession();session=data.session;
    if(session){show("app");await list();}else show("login");
  }
  $("savecfg").onclick=()=>{const c=cfg();if(!/^https:\/\//.test(c.url)||!c.key||!/^https:\/\//.test(c.api)){say("Confira URL, chave pública e endereço da API.");return;}localStorage.setItem("sariema-cloud-config",JSON.stringify(c));say("Configuração salva neste navegador.");init();};
  $("enter").onclick=async()=>{try{const {data,error}=await sb.auth.signInWithPassword({email:$("email").value.trim(),password:$("password").value});if(error)throw error;session=data.session;show("app");say("Acesso autorizado.");await list();}catch(e){say("Não foi possível entrar: "+e.message);}};
  async function call(path,opts={}){const r=await fetch(api+path,{...opts,headers:{"content-type":"application/json","authorization":"Bearer "+session.access_token,...(opts.headers||{})}});const d=await r.json();if(!r.ok)throw Error(d.error||"Falha na API");return d;}
  function resetForm(){editingId=null;$("title").value="";$("slug").value="";$("slug").disabled=false;$("body").value="";$("status").value="rascunho";$("create").textContent="Salvar rascunho";}
  async function list(){
    try{
      const rows=await call("/api/materias");$("list").replaceChildren();
      if(!rows.length){$("list").textContent="Nenhuma matéria cadastrada nesta base.";return;}
      rows.forEach(n=>{
        const d=document.createElement("div");d.className="item";
        const b=document.createElement("b");b.textContent=n.titulo;
        const p=document.createElement("span");p.className="muted";p.textContent=n.status+" · "+n.slug;
        const edit=document.createElement("button");edit.className="sec";edit.textContent="Editar";
        edit.onclick=()=>{editingId=n.id;$("title").value=n.titulo;$("slug").value=n.slug;$("slug").disabled=true;$("body").value=(n.conteudo&&n.conteudo.texto)||"";$("status").value=n.status==="publicado"?"rascunho":n.status;$("create").textContent="Salvar alterações";$("title").scrollIntoView({behavior:"smooth",block:"center"});};
        const trash=document.createElement("button");trash.className="danger";trash.textContent="Mover para lixeira";trash.disabled=n.status==="lixeira";
        trash.onclick=async()=>{if(!confirm("Mover esta matéria para a lixeira?"))return;try{await call("/api/materias/"+n.id,{method:"PATCH",body:JSON.stringify({status:"lixeira"})});say("Matéria movida para a lixeira.");await list();}catch(e){say("Não foi possível mover: "+e.message);}};
        d.append(b,p,document.createElement("br"),edit,trash);$("list").append(d);
      });
    }catch(e){say("Erro ao carregar matérias: "+e.message);}
  }
  $("create").onclick=async()=>{
    try{
      const title=$("title").value.trim(),slug=$("slug").value.trim().toLowerCase().replace(/[^a-z0-9-]+/g,"-").replace(/^-|-$/g,"");
      if(!title)throw Error("Preencha o título.");
      if(editingId){
        await call("/api/materias/"+editingId,{method:"PATCH",body:JSON.stringify({titulo:title,status:$("status").value,conteudo:{texto:$("body").value}})});
        say("Alterações salvas na base em nuvem.");
      }else{
        if(!slug)throw Error("Preencha o endereço curto.");
        await call("/api/materias",{method:"POST",body:JSON.stringify({titulo:title,slug,status:$("status").value,conteudo:{texto:$("body").value}})});
        say("Matéria salva na base em nuvem.");
      }
      resetForm();await list();
    }catch(e){say("Não foi possível salvar: "+e.message);}
  };
  $("reload").onclick=list;
  $("logout").onclick=async()=>{await sb.auth.signOut();session=null;show("login");say("Você saiu do painel.");};
  init();
})();
