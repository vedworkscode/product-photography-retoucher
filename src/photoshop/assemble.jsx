(function (j) {
    var old = app.displayDialogs, d, tmp, groups = [], layers = {};
    var c = charIDToTypeID, s = stringIDToTypeID;
    function log(text) {
        var f = File(j.out+"photoshop.log");
        f.open("a"); f.writeln(text); f.close();
    }
    function adjustment(name, type, target) {
        var desc = new ActionDescriptor(), ref = new ActionReference();
        ref.putClass(s("adjustmentLayer"));
        desc.putReference(c("null"),ref);
        var opts = new ActionDescriptor(), values = new ActionDescriptor();
        values.putEnumerated(s("presetKind"),s("presetKindType"),s("presetKindDefault"));
        opts.putObject(c("Type"),s(type),values);
        desc.putObject(c("Usng"),s("adjustmentLayer"),opts);
        executeAction(c("Mk  "),desc,DialogModes.NO);
        d.activeLayer.name = name;
        d.activeLayer.move(groups[target],ElementPlacement.INSIDE);
    }
    function exportPNG(name,transparent) {
        var copy = d.duplicate();
        if (!transparent) copy.flatten();
        copy.convertProfile("sRGB IEC61966-2.1", Intent.RELATIVECOLORIMETRIC,true,false);
        copy.bitsPerChannel = BitsPerChannelType.EIGHT;
        var opt = new PNGSaveOptions(); opt.compression = 1;
        copy.saveAs(File(j.out+name+".png"),opt,true);
        copy.close(SaveOptions.DONOTSAVECHANGES);
        log("export "+name);
    }
    function toggle(name) {
        var l = layers[name];
        l.visible = false;
        if (l.visible) throw Error(name);
        l.visible = true;
        if (!l.visible) throw Error(name);
        log("toggle "+name);
    }
    try {
        app.displayDialogs = DialogModes.NO;
        log("start "+app.version);
        var source = File(j.source), psd = File(j.out+"LED-strip-final.psd");
        for (var i=0;i<app.documents.length;i++) {
            var path = "";
            try { path = app.documents[i].fullName.fsName; } catch(ignore) {}
            if (path==source.fsName || path==psd.fsName) throw Error("Close source and target first");
        }
        tmp = app.open(source);
        d = tmp.duplicate("LED strip",true);
        tmp.close(SaveOptions.DONOTSAVECHANGES);
        var original = d.activeLayer;
        original.isBackgroundLayer = false;
        original.name = "Original Photograph";
        for (i=0;i<j.groups.length;i++) {
            var g = d.layerSets.add();
            g.name = "0"+i+" \u2014 "+j.groups[i];
            groups.push(g);
        }
        original.move(groups[0],ElementPlacement.INSIDE);
        groups[0].visible = false;
        for (i=0;i<j.layers.length;i++) {
            var row = j.layers[i], name = row[1];
            log(name);
            tmp = app.open(File(j.out+name+".png"));
            tmp.convertProfile(d.colorProfileName,Intent.RELATIVECOLORIMETRIC,true,false);
            tmp.bitsPerChannel = d.bitsPerChannel;
            tmp.activeLayer.duplicate(d,ElementPlacement.PLACEATBEGINNING);
            tmp.close(SaveOptions.DONOTSAVECHANGES);
            var l = d.layers[0];
            l.name = name;
            l.move(groups[row[0]],ElementPlacement.INSIDE);
            l.blendMode = BlendMode[row[2]];
            l.visible = row[0]!=1 || name=="Premium";
            if (row[0]>1) {
                d.activeLayer = l;
                var desc = new ActionDescriptor(), ref = new ActionReference();
                desc.putClass(c("Nw  "),c("Chnl"));
                ref.putEnumerated(c("Chnl"),c("Chnl"),c("Msk "));
                desc.putReference(c("At  "),ref);
                desc.putEnumerated(c("Usng"),c("UsrM"),c("RvlA"));
                executeAction(c("Mk  "),desc,DialogModes.NO);
            }
        }
        adjustment("Master intensity","levels",7);
        adjustment("Master colour","hueSaturation",7);
        if (groups.length>8) adjustment("Output contrast","curves",8);
        exportPNG("before",false);
        var opts = new PhotoshopSaveOptions();
        opts.layers=true; opts.embedColorProfile=true;
        d.saveAs(psd,opts,true);
        d.close(SaveOptions.DONOTSAVECHANGES);
        d = app.open(psd);
        if (d.width.as("px")!=j.width || d.height.as("px")!=j.height || d.layerSets.length!=j.groups.length)
            throw Error("Document mismatch");
        log("reopened "+d.width.as("px")+"x"+d.height.as("px")+" "+d.colorProfileName);
        for (i=0;i<j.groups.length;i++) groups[i]=d.layerSets.getByName("0"+i+" \u2014 "+j.groups[i]);
        if (groups[4].layers.length!=2 || groups[5].layers.length!=2) throw Error("Unexpected lighting stack");
        if (groups[0].visible || !groups[0].artLayers.getByName("Original Photograph")) throw Error("source");
        for (i=0;i<j.layers.length;i++) {
            row=j.layers[i];
            l=groups[row[0]].artLayers.getByName(row[1]);
            if (l.kind!=LayerKind.NORMAL) throw Error(row[1]);
            layers[row[1]]=l;
            if (row[0]>1) toggle(row[1]);
        }
        for (i=0;i<2;i++) {
            l=groups[7].artLayers[i];
            log(l.name+" "+l.kind);
            l.opacity=60; l.opacity=100;
        }
        exportPNG("premium-preview",false);
        layers.Premium.visible=false;
        var variants=["Black","Grey","White"];
        for (i=0;i<3;i++) {
            name=variants[i];
            layers[name].visible=true;
            layers["Surface Light Spill"].opacity=[85,32,0][i];
            exportPNG(name+"-test",false);
            layers[name].visible=false;
        }
        groups[2].visible=false; groups[5].visible=false; groups[6].visible=false;
        layers["Inner Glow"].visible=false;
        exportPNG("isolated",true);
        d.close(SaveOptions.DONOTSAVECHANGES);
        log("PASS");
        return "PASS";
    } catch(e) {
        log("FAIL "+e.line+" "+e.message);
        throw e;
    } finally { app.displayDialogs=old; }
})(job);
