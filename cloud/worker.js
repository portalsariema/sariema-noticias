// Sariema Notícias — API privada. Segredos: SUPABASE_URL, SUPABASE_ANON_KEY,
// SUPABASE_SERVICE_ROLE_KEY, ALLOWED_ORIGIN e ADMIN_EMAIL.
const json = (data, status = 200, origin = "") => new Response(JSON.stringify(data), {
  status, headers: {
    "content-type":"application/json; charset=utf-8","cache-control":"no-store",
    "x-content-type-options":"nosniff","access-control-allow-origin":origin,
    "access-control-allow-headers":"authorization, content-type",
    "access-control-allow-methods":"GET, POST, PATCH, OPTIONS","vary":"Origin"
  }
});
const ADS = new Set(["tv","topo","canto","faixa","estradas","lateral","materia","rodape","clima","guia"]);
const CONFIG_KEYS = new Set(["nome","sobrenome","lema","descricao","whatsapp","whatsapp_mostra","instagram","radar","endereco","dominio","simbolo","titular","documento","contato_lgpd","facebook","youtube","tiktok","radio"]);
const safe = v => String(v ?? "").trim();
const validDate = v => /^\d{4}-\d{2}-\d{2}$/.test(v) && !Number.isNaN(Date.parse(v+"T00:00:00Z"));

export default {
 async fetch(request, env) {
  const origin=request.headers.get("Origin")||"";
  if(!env.ALLOWED_ORIGIN || origin!==env.ALLOWED_ORIGIN) return json({error:"Origem não autorizada."},403);
  if(request.method==="OPTIONS") return new Response(null,{status:204,headers:{
   "access-control-allow-origin":origin,"access-control-allow-headers":"authorization, content-type",
   "access-control-allow-methods":"GET, POST, PATCH, OPTIONS","access-control-max-age":"86400","vary":"Origin"
  }});
  if(!["GET","POST","PATCH"].includes(request.method)) return json({error:"Método não permitido."},405,origin);
  const url=new URL(request.url);
  if(url.pathname==="/health" && request.method==="GET") return json({ok:true,service:"sariema-api"},200,origin);
  if(!env.SUPABASE_URL||!env.SUPABASE_ANON_KEY||!env.SUPABASE_SERVICE_ROLE_KEY||!env.ADMIN_EMAIL)
   return json({error:"API ainda não configurada pelo administrador."},503,origin);
  const token=(request.headers.get("Authorization")||"").replace(/^Bearer\s+/i,"");
  if(!token) return json({error:"Entre no painel."},401,origin);
  try {
   const root=env.SUPABASE_URL.replace(/\/$/,"");
   const auth=await fetch(root+"/auth/v1/user",{headers:{apikey:env.SUPABASE_ANON_KEY,authorization:"Bearer "+token}});
   if(!auth.ok) return json({error:"Sessão inválida ou expirada."},401,origin);
   const user=await auth.json();
   if(!user?.id||safe(user.email).toLowerCase()!==safe(env.ADMIN_EMAIL).toLowerCase())
    return json({error:"Este usuário não está autorizado a administrar o portal."},403,origin);
   const key=env.SUPABASE_SERVICE_ROLE_KEY;
   const headers={apikey:key,authorization:"Bearer "+key,"content-type":"application/json",prefer:"return=representation"};
   const table=(name,query="")=>root+"/rest/v1/"+name+query;
   const requestDb=async(path,method="GET",body)=>{
    const r=await fetch(path,{method,headers,...(body===undefined?{}:{body:JSON.stringify(body)})});
    const txt=await r.text();let data;try{data=txt?JSON.parse(txt):{};}catch{data={error:"Resposta inválida do banco."};}
    return json(data,r.status,origin);
   };

   if(url.pathname==="/api/materias"&&request.method==="GET")
    return requestDb(table("sariema_materias","?select=id,slug,titulo,status,conteudo,criado_em,atualizado_em&order=atualizado_em.desc&limit=200"));
   if(url.pathname==="/api/materias"&&request.method==="POST"){
    const b=await request.json(),slug=safe(b.slug).toLowerCase(),titulo=safe(b.titulo);
    if(!/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(slug)||slug.length>180)return json({error:"Endereço curto inválido."},400,origin);
    if(!titulo||titulo.length>180)return json({error:"Título obrigatório (até 180 caracteres)."},400,origin);
    const status=["rascunho","publicado","agendada"].includes(b.status)?b.status:"rascunho";
    const conteudo=b.conteudo&&typeof b.conteudo==="object"&&!Array.isArray(b.conteudo)?b.conteudo:{};
    return requestDb(table("sariema_materias"),"POST",{slug,titulo,status,conteudo});
   }
   const m=url.pathname.match(/^\/api\/materias\/([0-9a-f-]{36})$/i);
   if(m&&request.method==="PATCH"){
    const b=await request.json(),u={};
    if(typeof b.titulo==="string"&&safe(b.titulo)&&b.titulo.length<=180)u.titulo=safe(b.titulo);
    if(b.conteudo&&typeof b.conteudo==="object"&&!Array.isArray(b.conteudo))u.conteudo=b.conteudo;
    if(["rascunho","publicado","agendada","lixeira"].includes(b.status))u.status=b.status;
    if(!Object.keys(u).length)return json({error:"Nenhum campo válido."},400,origin);
    u.atualizado_em=new Date().toISOString();
    return requestDb(table("sariema_materias","?id=eq."+m[1]),"PATCH",u);
   }

   if(url.pathname==="/api/anuncios"&&request.method==="GET")
    return requestDb(table("sariema_anuncios","?select=*&order=criado_em.desc&limit=300"));
   if(url.pathname==="/api/anuncios"&&request.method==="POST"){
    const b=await request.json(),empresa=safe(b.empresa),vaga=safe(b.vaga),de=safe(b.de),ate=safe(b.ate),link=safe(b.link);
    if(!empresa||empresa.length>60)return json({error:"Informe a empresa (até 60 caracteres)."},400,origin);
    if(!ADS.has(vaga))return json({error:"Espaço publicitário inválido."},400,origin);
    if(!validDate(de)||!validDate(ate)||ate<de)return json({error:"Confira as datas do anúncio."},400,origin);
    if(link.length>200|| (link&&!/^https?:\/\/\S+$/i.test(link)&&!/^\+?[0-9 ()-]{10,20}$/.test(link)))
     return json({error:"Informe um link https:// ou telefone com DDD."},400,origin);
    const valor=Math.max(0,Math.min(2147483647,Math.round(Number(b.valor)||0)));
    if(!safe(b.arte)&&!["canto","estradas","clima","guia"].includes(vaga))
     return json({error:"Este espaço exige uma arte enviada."},400,origin);
    return requestDb(table("sariema_anuncios"),"POST",{id:crypto.randomUUID().replace(/-/g,"").slice(0,8),empresa,vaga,arte:safe(b.arte),link,de,ate,valor,pago:b.pago==="sim"?"sim":"nao"});
   }
   const ad=url.pathname.match(/^\/api\/anuncios\/([a-f0-9]{8})$/i);
   if(ad&&request.method==="PATCH"){
    const b=await request.json(),u={};
    if(typeof b.pago==="string"&&["sim","nao"].includes(b.pago))u.pago=b.pago;
    if(typeof b.arte==="string"&&b.arte.length<300)u.arte=b.arte;
    if(!Object.keys(u).length)return json({error:"Nenhum campo válido."},400,origin);
    u.atualizado_em=new Date().toISOString();
    return requestDb(table("sariema_anuncios","?id=eq."+ad[1]),"PATCH",u);
   }

   if(url.pathname==="/api/config"&&request.method==="GET"){
    const r=await fetch(table("sariema_config","?id=eq.1&select=dados"),{headers});
    const d=await r.json();return json(d?.[0]?.dados||{},r.status,origin);
   }
   if(url.pathname==="/api/config"&&request.method==="PATCH"){
    const b=await request.json(),dados={};
    for(const [k,v] of Object.entries(b||{}))if(CONFIG_KEYS.has(k))dados[k]=safe(v).slice(0,1000);
    if(!Object.keys(dados).length)return json({error:"Nenhuma configuração reconhecida."},400,origin);
    const current=await fetch(table("sariema_config","?id=eq.1&select=dados"),{headers});
    const rows=await current.json(),merged={...(rows?.[0]?.dados||{}),...dados};
    return requestDb(table("sariema_config","?id=eq.1"),"PATCH",{dados:merged,atualizado_em:new Date().toISOString()});
   }

   if(url.pathname==="/api/upload"&&request.method==="POST"){
    const b=await request.json(),data=safe(b.data),mime=safe(b.mime);
    const match=data.match(/^data:(image\/(?:jpeg|png|webp));base64,([A-Za-z0-9+/=]+)$/);
    if(!match||match[1]!==mime)return json({error:"Envie uma imagem JPG, PNG ou WebP válida."},400,origin);
    const raw=atob(match[2]);if(raw.length>8*1024*1024)return json({error:"A imagem deve ter no máximo 8 MB."},413,origin);
    const ext=mime==="image/jpeg"?"jpg":mime.split("/")[1],name=crypto.randomUUID()+"."+ext;
    const bytes=Uint8Array.from(raw,c=>c.charCodeAt(0));
    const up=await fetch(root+"/storage/v1/object/sariema-media/"+name,{method:"POST",headers:{apikey:key,authorization:"Bearer "+key,"content-type":mime,"x-upsert":"false"},body:bytes});
    if(!up.ok)return json({error:"Falha ao armazenar a imagem."},up.status,origin);
    return json({path:name,url:root+"/storage/v1/object/public/sariema-media/"+name},201,origin);
   }
   return json({error:"Rota não encontrada."},404,origin);
  }catch(e){return json({error:"Falha ao acessar o armazenamento. Nenhuma confirmação foi emitida."},502,origin);}
 }
};
