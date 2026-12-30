package dev.terrasettlements;

import java.io.*;
import java.util.*;
import java.nio.charset.StandardCharsets;
import java.security.*;

/**
 * An asset may be loadable for previously serialized structure starts without
 * being eligible to draw again. Approval is for the bytes actually seen by
 * the independent visual reviewer, not any future model reusing its name.
 */
final class ArchitectureReview {
    private static final String PATH="/assets/terra_settlements/architecture-approved.tsv";
    private static final Map<String,String> HASHES=read();
    private static Map<String,String> read(){
        Map<String,String> hashes=new LinkedHashMap<>();
        try(var stream=ArchitectureReview.class.getResourceAsStream(PATH)){
            if(stream==null)throw new IllegalStateException("Missing architectural review ledger");
            for(String line:new String(stream.readAllBytes(),StandardCharsets.UTF_8).split("\\R")){
                if(line.isBlank()||line.startsWith("#"))continue;
                String[] words=line.split("\\s+");
                if(words.length!=2||!words[0].matches("[a-z0-9_]+")||!words[1].matches("[0-9a-f]{64}")
                    ||hashes.put(words[0],words[1])!=null)throw new IllegalStateException("Invalid review entry: "+line);
            }
        } catch(IOException e){throw new UncheckedIOException(e);}
        return Map.copyOf(hashes);
    }
    static boolean approved(String archetype){return HASHES.containsKey(archetype);}
    static boolean reviewedCollection(String id){return HeritageResidences.owns(id)||id.startsWith("v07_16_")||id.startsWith("v16_mit_port_")||id.startsWith("v17_")||id.startsWith("v07_17_")||id.startsWith("v19_trek_")||id.equals("v25_trek_charter_keep");}
    static void validate(String id,byte[] json){
        String expected=HASHES.get(id);if(expected==null){
            if(HeritageResidences.owns(id)||id.startsWith("v19_trek_")||id.equals("v25_trek_charter_keep"))throw new IllegalStateException("Unapproved author geometry: "+id);
            return;
        }
        try {
            String actual=HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(json));
            if(!actual.equals(expected))throw new IllegalStateException("Architecture changed since visual sign-off: "+id);
        } catch(NoSuchAlgorithmException e){throw new AssertionError(e);}
    }
    static void validateCatalogue(Set<String> ids){for(String id:HASHES.keySet())if(!ids.contains(id))throw new IllegalStateException("Approved architecture absent from catalogue: "+id);}
    private ArchitectureReview(){}
}
