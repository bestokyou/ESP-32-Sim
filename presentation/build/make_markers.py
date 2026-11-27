import json,struct,copy,sys,os
src,outdir=sys.argv[1],sys.argv[2]
d=open(src,'rb').read()
L=struct.unpack('<I',d[12:16])[0]; j=json.loads(d[20:20+L]); rest=d[20+L:]
GROUPS={
 'esp32':['ESP32_Board','ESP32_Shield_deco','ESP32_Module_Castellations'],
 'rgb':['RGB_LED'],'sht':['SHT31_Sensor','SHT31_Sensor_Legs'],
 'rst':['RST_Button_Cap','RST_Button_Body'],'oled':['OLED_Screen'],
 'btna':['BTN_A_Cap','BTN_A_Body'],'btnb':['BTN_B_Cap','BTN_B_Body'],
 'relay1':['RELAY1'],'relay2':['RELAY2'],'pot':['POT_VR','POT_VR_box'],
 'buzzer':['BUZZER'],'usb':['USB_Port','USB_Port_MountTabs'],'gpio':['GPIO_Header','GPIO_Header_Pins'],
 'conn':['I2C_Connector','UART2_Connector'],
}
for g,names in GROUPS.items():
    jj=copy.deepcopy(j)
    jj['materials'].append({'name':'MARK','pbrMetallicRoughness':{'baseColorFactor':[1,0,1,1],'metallicFactor':0,'roughnessFactor':1},'emissiveFactor':[1,0,1]})
    mi=len(jj['materials'])-1
    for n in jj['nodes']:
        if n.get('name') in names and 'mesh' in n:
            m=copy.deepcopy(jj['meshes'][n['mesh']])
            for p in m['primitives']: p['material']=mi
            jj['meshes'].append(m); n['mesh']=len(jj['meshes'])-1
    js=json.dumps(jj,separators=(',',':')).encode()
    js+=b' '*((4-len(js)%4)%4)
    body=struct.pack('<II',len(js),0x4E4F534A)+js+rest
    open(os.path.join(outdir,g+'.glb'),'wb').write(b'glTF'+struct.pack('<II',2,12+len(body))+body)
print('ok',list(GROUPS))
