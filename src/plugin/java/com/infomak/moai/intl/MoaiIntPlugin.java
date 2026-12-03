package com.infomak.moai.intl;

import com.infomak.moai.contract.IPlugin;
import com.infomak.moai.contract.PluginChannel;
import com.infomak.moai.contract.PluginManifest;
import com.infomak.moai.contract.ResolveRequest;
import com.infomak.moai.contract.ResolveResult;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Plugin .dex v1 — Moai Internacional.
 *
 * Expone los streams HLS publicos del repositorio world_ip_tv
 * (https://github.com/Romaxa55/world_ip_tv), validados al momento de
 * generar el catalogo. Cada canal resuelve a su URL HLS directa; el motor
 * ExoPlayer de moai3 se encarga del resto.
 *
 * El catalogo (id -> nombre/url) vive en {@link MoaiIntCatalog}, generado
 * por scripts/build_catalog.py. manifest.json es la fuente que usa la app
 * para listar los canales; este metodo manifest() queda como espejo del
 * contrato.
 */
public final class MoaiIntPlugin implements IPlugin {

    private static final String PLUGIN_ID = "moai_int";
    private static final String PLUGIN_NAME = "Moai Internacional";
    private static final String PLUGIN_VERSION = "1.0.0";
    private static final String PLUGIN_TAG = "Intl";
    private static final String PLUGIN_CLASS =
        "com.infomak.moai.intl.MoaiIntPlugin";

    private static final String FORMAT_HLS = "hls";

    /** UA de navegador: muchos CDN rechazan el UA por defecto de ExoPlayer. */
    private static final String DEFAULT_UA =
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            + "(KHTML, like Gecko) Chrome/133.0.0.0 Safari/537.36";

    private static final List<PluginChannel> CANALES;

    static {
        List<PluginChannel> list = new ArrayList<PluginChannel>(MoaiIntCatalog.SIZE);
        for (MoaiIntCatalog.Entrada e : MoaiIntCatalog.all()) {
            list.add(new PluginChannel(e.id, e.nombre, "", "General", ""));
        }
        CANALES = list;
    }

    public MoaiIntPlugin() {
    }

    @Override
    public PluginManifest manifest() {
        return new PluginManifest(
            PLUGIN_ID,
            PLUGIN_NAME,
            PLUGIN_VERSION,
            1,
            1,
            CANALES,
            PLUGIN_CLASS,
            PLUGIN_TAG);
    }

    @Override
    public ResolveResult resolve(ResolveRequest request) {
        final String channelId = request.getChannelId();
        final MoaiIntCatalog.Entrada e = MoaiIntCatalog.byId(channelId);
        if (e == null) {
            throw new IllegalArgumentException(
                "MoaiInt: canal desconocido " + channelId);
        }

        Map<String, String> headers = new LinkedHashMap<String, String>();
        headers.put("User-Agent", DEFAULT_UA);
        headers.put("Accept", "*/*");

        // Los streams de world_ip_tv son playlists HLS publicas.
        return new ResolveResult(e.url, headers, null, FORMAT_HLS, 0L);
    }

    // --------------------------------------------------------- autotest (JVM)
    public static void main(String[] args) throws Exception {
        MoaiIntPlugin p = new MoaiIntPlugin();
        PluginManifest m = p.manifest();
        System.out.println("manifest: " + m.getId() + " v" + m.getVersion()
            + " canales=" + m.getCanales().size());
        int n = 0;
        for (MoaiIntCatalog.Entrada e : MoaiIntCatalog.all()) {
            ResolveResult r = p.resolve(new ResolveRequest(e.id, 0));
            if (!"hls".equals(r.getFormat()) || r.getUrl() == null
                || r.getUrl().isEmpty()) {
                throw new IllegalStateException("resolve invalido: " + e.id);
            }
            if (n++ < 5) {
                System.out.println("  " + e.id + " -> " + r.getUrl());
            }
        }
        System.out.println("resolve OK para " + n + " canales");
    }
}
