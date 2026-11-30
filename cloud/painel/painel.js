(() => {
 const $=id=>document.getElementById(id);
 let sb,session,api,editingId=null,editingContent={};
 const say=t=>$("message").textContent=t;
 const cfg=()=>({url:$("surl").value.trim(),key:$("skey").value.trim(),api:$("api").value.trim().replace(/\/$/,"")});
 const esc=s=>String(s??"");
 function show(id){["config","login","app"].forEach(x=>$(x).classList.toggle("hidden",x!==id));}
 async function init(){
  const c=JSON.parse(localStorage.getItem("sariema-cloud-config")||"null");
  if(!c){show("config");return;}
  $("surl").value=c.url;$("skey").value=c.key;$("api").value=c.api;
  if(!window.supabase){say("Não foi possível carregar a autenticação.");show("config");return;}
  sb=window.supabase.createClient(c.url,c.key);api=c.api;
  const {data}=await sb.auth.getSession();session=data.session;
  if(session){show("app");await Promise.all([list(),listAds(),loadConfig()]);}else show("login");
 }
 $("savecfg").onclick=()=>{const c=cfg();if(!/^https:\/\//.test(c.url)||!c.key||!/^https:\/\//.test(c.api)){say("Confira URL, chave pública e endereço da API.");return;}localStorage.setItem("sariema-cloud-config",JSON.stringify(c));say("Configuração salva neste navegador.");init();};
 $("enter").onclick=async()=>{try{const {data,error}=await sb.auth.signInWithPassword({email:$("email").value.trim(),password:$("password").value});if(error)throw error;session=data.session;show("app");say("Acesso autorizado.");await Promise.all([list(),listAds(),loadConfig()]);}catch(e){say("Não foi possível entrar: "+e.message);}};
 async function call(path,opts={}){const r=await fetch(api+path,{...opts,headers:{"content-type":"application/json","authorization":"Bearer "+session.access_token,...(opts.headers||{})}});const d=await r.json();if(!r.ok)throw Error(d.error||"Falha na API");return d;}
 function resetForm(){editingId=null;editingContent={};$("title").value="";$("slug").value="";$("slug").disabled=false;$("body").value="";$("status").value="rascunho";$("create").textContent="Salvar rascunho";$("materia-form-title").textContent="Nova matéria / rascunho";}
 async function list(){
  try{const rows=await call("/api/materias");$("list").replaceChildren();if(!rows.length){$("list").textContent="Nenhuma matéria cadastrada nesta base.";return;}
   rows.forEach(n=>{const d=document.createElement("div");d.className="item";const b=document.createElement("b");b.textContent=n.titulo;const p=document.createElement("span");p.className="muted";p.textContent=n.status+" · "+n.slug;
    const edit=document.createElement("button");edit.className="sec";edit.textContent="Editar";edit.onclick=()=>{editingId=n.id;editingContent=n.conteudo||{};$("title").value=n.titulo;$("slug").value=n.slug;$("slug").disabled=true;$("body").value=(n.conteudo&&n.conteudo.texto)||((n.conteudo&&Array.isArray(n.conteudo.corpo))?n.conteudo.corpo.map(x=>Array.isArray(x)?x[1]:String(x)).join("\\n\\n"):"");$("status").value=["rascunho","agendada"].includes(n.status)?n.status:"rascunho";$("create").textContent="Salvar alterações";$("materia-form-title").textContent="Editar matéria";$("title").scrollIntoView({behavior:"smooth",block:"center"});};
    const trash=document.createElement("button");trash.className="danger";trash.textContent="Mover para lixeira";trash.disabled=n.status==="lixeira";trash.onclick=async()=>{if(!confirm("Mover esta matéria para a lixeira?"))return;try{await call("/api/materias/"+n.id,{method:"PATCH",body:JSON.stringify({status:"lixeira"})});say("Matéria movida para a lixeira.");await list();}catch(e){say(e.message);}};
    d.append(b,p,document.createElement("br"),edit,trash);$("list").append(d);
   });
  }catch(e){say("Erro ao carregar matérias: "+e.message);}
 }
 $("create").onclick=async()=>{try{const title=$("title").value.trim(),slug=$("slug").value.trim().toLowerCase().replace(/[^a-z0-9-]+/g,"-").replace(/^-|-$/g,"");if(!title)throw Error("Preencha o título.");
  if(editingId)await call("/api/materias/"+editingId,{method:"PATCH",body:JSON.stringify({titulo:title,status:$("status").value,conteudo:{...editingContent,texto:$("body").value}})});
  else{if(!slug)throw Error("Preencha o endereço curto.");await call("/api/materias",{method:"POST",body:JSON.stringify({titulo:title,slug,status:$("status").value,conteudo:{texto:$("body").value}})});}
  say("Matéria salva na base em nuvem.");resetForm();await list();
 }catch(e){say("Não foi possível salvar: "+e.message);}};
 async function upload(file){
  if(!file)return "";
  if(!["image/jpeg","image/png","image/webp"].includes(file.type))throw Error("Use JPG, PNG ou WebP.");
  if(file.size>8*1024*1024)throw Error("A imagem deve ter até 8 MB.");
  const data=await new Promise((resolve,reject)=>{const r=new FileReader();r.onload=()=>resolve(r.result);r.onerror=()=>reject(Error("Falha ao ler imagem."));r.readAsDataURL(file);});
  const result=await call("/api/upload",{method:"POST",body:JSON.stringify({data,mime:file.type})});
  return result.url;
 }
 $("ad-image").onchange=()=>{const f=$("ad-image").files[0];uploadedImage=null;if(!f){$("ad-preview").classList.add("hidden");return;}const u=URL.createObjectURL(f);$("ad-preview").src=u;$("ad-preview").classList.remove("hidden");};
 async function listAds(){
  try{const rows=await call("/api/anuncios");$("ads-list").replaceChildren();if(!rows.length){$("ads-list").textContent="Nenhum anúncio cadastrado na base em nuvem.";return;}
   rows.forEach(a=>{const d=document.createElement("div");d.className="item";if(a.arte){const im=document.createElement("img");im.className="ad-img";im.src=a.arte.startsWith("http")?a.arte:im.src;im.alt="Arte do anúncio";d.append(im);}
    const b=document.createElement("b");b.textContent=a.empresa+" · "+a.vaga;const p=document.createElement("span");p.className="muted";p.textContent=a.de+" até "+a.ate+" · R$ "+Number(a.valor||0).toLocaleString("pt-BR")+" · "+(a.pago==="sim"?"Pago":"Pendente");
    const toggle=document.createElement("button");toggle.className="sec";toggle.textContent=a.pago==="sim"?"Marcar pendente":"Marcar pago";toggle.onclick=async()=>{try{await call("/api/anuncios/"+a.id,{method:"PATCH",body:JSON.stringify({pago:a.pago==="sim"?"nao":"sim"})});await listAds();say("Situação do anúncio atualizada.");}catch(e){say(e.message);}};
    d.append(b,p,toggle);$("ads-list").append(d);
   });
  }catch(e){say("Erro ao carregar anúncios: "+e.message);}
 }
 $("ad-save").onclick=async()=>{try{
  const file=$("ad-image").files[0],slot=$("ad-slot").value;
  let arte="";if(file)arte=await upload(file);
  if(!arte&&!["canto","estradas","clima","guia"].includes(slot))throw Error("Este espaço exige a arte do anúncio.");
  await call("/api/anuncios",{method:"POST",body:JSON.stringify({empresa:$("ad-company").value.trim(),vaga:slot,de:$("ad-from").value,ate:$("ad-until").value,link:$("ad-link").value.trim(),valor:$("ad-value").value,pago:$("ad-paid").value,arte})});
  ["ad-company","ad-from","ad-until","ad-link","ad-value","ad-image"].forEach(id=>$(id).value="");$("ad-preview").classList.add("hidden");say("Anúncio salvo na base em nuvem.");await listAds();
 }catch(e){say("Não foi possível salvar o anúncio: "+e.message);}};
 const configFields=["nome","sobrenome","lema","descricao","whatsapp_mostra","instagram","endereco","radar","titular","documento","contato_lgpd"];
 async function loadConfig(){try{const c=await call("/api/config");configFields.forEach(k=>{const el=$("cfg-"+k);if(el)el.value=c[k]||"";});}catch(e){say("Não foi possível carregar configurações: "+e.message);}}
 $("cfg-save").onclick=async()=>{try{const c={};configFields.forEach(k=>c[k]=$("cfg-"+k).value.trim());if(!c.lema)throw Error("Informe o slogan.");await call("/api/config",{method:"PATCH",body:JSON.stringify(c)});say("Configurações salvas na nuvem. O portal público não foi alterado.");}catch(e){say("Não foi possível salvar: "+e.message);}};
 $("reload").onclick=async()=>{await Promise.all([list(),listAds(),loadConfig()]);say("Dados atualizados.");};
 $("cancel-edit").onclick=resetForm;
 $("logout").onclick=async()=>{await sb.auth.signOut();session=null;show("login");say("Você saiu do painel.");};
 init();
})();
