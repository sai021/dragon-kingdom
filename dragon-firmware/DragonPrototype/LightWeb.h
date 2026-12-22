#pragma once
// Included within DragonWeb, alongside the other parent settings routes.
void registerLightRoutes(){
 server.on("/api/light",HTTP_GET,[]{
  if(!authorizeParent())return;
  reply(200,String("{\"curve\":")+quote(ambient.curve==1?"gentle":"bright")+"}");
 });
 server.on("/api/light",HTTP_POST,[]{
  if(!authorizeParent())return;
  if(firmwareOperationBusy()){
   server.send(409,"text/plain","Wait for the firmware operation to finish.");return;
  }
  String curve=server.arg("curve");
  if(curve!="bright"&&curve!="gentle"&&curve!="normal"){
   server.send(400,"text/plain","Choose Gentle or Bright room lighting.");return;
  }
  if(!saveLightCurve(curve=="gentle"?1:0)){
   server.send(500,"text/plain","Room lighting could not be saved. Try again.");return;
  }
  reply(200,String("{\"curve\":")+quote(ambient.curve==1?"gentle":"bright")+"}");
 });
}
