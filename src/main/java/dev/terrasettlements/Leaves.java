package dev.terrasettlements;

import java.nio.charset.StandardCharsets;
import java.util.*;
import java.io.*;
import net.minecraft.ChatFormatting;
import net.fabricmc.fabric.api.event.player.UseItemCallback;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionResult;
import net.minecraft.core.component.DataComponents;
import net.minecraft.network.chat.Component;
import net.minecraft.server.network.Filterable;
import net.minecraft.world.item.*;
import net.minecraft.world.item.component.*;

/** The server embeds English fallback text; each reader resolves their own language. */
final class Leaves {
    private static final String REVISION = "kenomaTextEdition";
    private static final int EDITION = 3;
    private static final Map<String,String[]> texts = table("kenoma.tsv");
    // Original English fallback and page order are our strict whitelist for updating saved stacks.
    private static final Map<String,String[]> original35 = table("kenoma-original-35.tsv");

    private static final Map<String,String[]> printed36 = table("kenoma-original-36.tsv");
    static void checkIndexes(Set<String> required){
        var keys=new HashSet<>(texts.keySet());keys.removeAll(Set.of("notice","sites","tiers"));
        if(!keys.equals(required))throw new IllegalStateException("Kenoma: the text and distribution catalogues do not match");
    }
    private static Map<String,String[]> table(String name) {
        Map<String,String[]> result=new HashMap<>();
        try(var r=new BufferedReader(new InputStreamReader(Objects.requireNonNull(
                Leaves.class.getResourceAsStream("/assets/terra_settlements/"+name)),StandardCharsets.UTF_8))){
            r.lines().forEach(s->{var a=s.split("\t",-1);result.put(a[0],Arrays.copyOfRange(a,1,a.length));});
        } catch(IOException ex){throw new UncheckedIOException(ex);}
        return Map.copyOf(result);
    }
    private static ArrayList<Filterable<Component>> pages(String id){
        var pages=new ArrayList<Filterable<Component>>();
        for(int i=1;i<texts.get(id).length;i++)pages.add(Filterable.passThrough(tr(id,i)));
        return pages;
    }
    static void installMigration(){
        UseItemCallback.EVENT.register((player,world,hand)->{
            if(player instanceof ServerPlayer p && refreshIfOld(p.getItemInHand(hand))){
                p.getInventory().setChanged();
                p.containerMenu.broadcastChanges(); // Send new stack before vanilla's open-book packet.
            }
            return InteractionResult.PASS;
        });
    }
    /** Never scans storage or forces a chunk. Only canonical pages in the used, marked book change.
     * Keep all other components (including anvil names), the vanilla copy generation and the exact
     * destination page incl. style, coordinates and filtering. A modified book is left untouched. */
    static boolean refreshIfOld(ItemStack item){
        if(!item.is(Items.WRITTEN_BOOK))return false;
        var data=item.get(DataComponents.CUSTOM_DATA);
        if(data==null)return false;
        var tag=data.copyTag();
        int prev=tag.getIntOr(REVISION,0);if(prev!=0&&prev!=2)return false; // 0.35 and 0.36 signed prints only.
        String id=tag.getStringOr("kenoma35","");
        var old=(prev==2?printed36:original35).get(id);
        var book=item.get(DataComponents.WRITTEN_BOOK_CONTENT);
        if(old==null||book==null||!book.author().equals("411")
                ||!book.title().equals(Filterable.passThrough(old[0])))return false;
        boolean addressed=tag.contains("kenomaPos");
        int count=old.length-1;
        if(book.pages().size()!=count+(addressed?1:0))return false;
        for(int i=1;i<=count;i++){
            Component expected=Component.translatableWithFallback("terra_settlements.kenoma."+id+"."+i,old[i].replace("|","\n"));
            if(!book.pages().get(i-1).equals(Filterable.passThrough(expected)))return false;
        }
        var result=pages(id);
        if(addressed)result.add(book.pages().get(count));
        item.set(DataComponents.WRITTEN_BOOK_CONTENT,new WrittenBookContent(
                Filterable.passThrough(texts.get(id)[0]),book.author(),book.generation(),List.copyOf(result),book.resolved()));
        CustomData.update(DataComponents.CUSTOM_DATA,item,t->t.putInt(REVISION,EDITION));
        return true;
    }
    static Component tr(String id,int i){
        return Component.translatableWithFallback("terra_settlements.kenoma."+id+"."+i,texts.get(id)[i].replace("|","\n"));
    }
    static String id(ItemStack item){
        if(!item.is(Items.WRITTEN_BOOK))return "";
        var data=item.get(DataComponents.CUSTOM_DATA);
        return data==null?"":data.copyTag().getStringOr("kenoma35","");
    }
    static ItemStack make(String id){
        boolean illustrated=id.startsWith("seal")||id.equals("apoc")||id.equals("epilogue");
        boolean rare=illustrated||KenomaShelves.grade(id)==5;
        ItemStack item=new ItemStack(Items.WRITTEN_BOOK);
        String model=illustrated||id.equals("begin")?id:Pilgrimage.routes.containsKey(id)?"route":"leaf";
        item.set(DataComponents.ITEM_MODEL,TerraSettlements.id("kenoma/"+model));
        var a=texts.get(id);
        var pages=pages(id);
        item.set(DataComponents.WRITTEN_BOOK_CONTENT,new WrittenBookContent(Filterable.passThrough(a[0]),"411",0,List.copyOf(pages),true));
        item.set(DataComponents.CUSTOM_NAME,Component.empty().append(tr(id,0)).withStyle(rare?ChatFormatting.GOLD:ChatFormatting.AQUA));
        item.set(DataComponents.ENCHANTMENT_GLINT_OVERRIDE,rare);
        item.set(DataComponents.RARITY,rare?Rarity.EPIC:Rarity.UNCOMMON);
        CustomData.update(DataComponents.CUSTOM_DATA,item,t->{t.putString("kenoma35",id);t.putInt(REVISION,EDITION);});
        return item;
    }
    static void addAddress(ItemStack item,Component line){
        var b=item.get(DataComponents.WRITTEN_BOOK_CONTENT);
        var pages=new ArrayList<>(b.pages());
        pages.add(Filterable.passThrough(line));
        item.set(DataComponents.WRITTEN_BOOK_CONTENT,new WrittenBookContent(b.title(),b.author(),b.generation(),List.copyOf(pages),true));
    }
}
