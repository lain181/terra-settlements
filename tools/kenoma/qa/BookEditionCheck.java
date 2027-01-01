package dev.terrasettlements;

import java.io.*;
import java.util.*;
import java.nio.charset.StandardCharsets;
import net.minecraft.SharedConstants;
import net.minecraft.server.Bootstrap;
import net.minecraft.core.component.DataComponents;
import net.minecraft.network.chat.Component;
import net.minecraft.server.network.Filterable;
import net.minecraft.world.item.*;
import net.minecraft.world.item.component.*;

/** Offline old-save test using real Minecraft ItemStacks. Never shipped in the runtime JAR. */
public final class BookEditionCheck {
    private static void require(boolean valid, String why) { if (!valid) throw new AssertionError(why); }
    private static ItemStack original(String id,String[] row,boolean addressed, int generation){
        var book=new ItemStack(Items.WRITTEN_BOOK);
        var pages=new ArrayList<Filterable<Component>>();
        for(int i=1;i<row.length;i++)
            pages.add(Filterable.passThrough(Component.translatableWithFallback("terra_settlements.kenoma."+id+"."+i,row[i].replace("|","\n"))));
        book.set(DataComponents.WRITTEN_BOOK_CONTENT,new WrittenBookContent(Filterable.passThrough(row[0]),"411",generation,pages,true));
        CustomData.update(DataComponents.CUSTOM_DATA,book,t->{t.putString("kenoma35",id);t.putString("customMark","kept");});
        book.set(DataComponents.CUSTOM_NAME,Component.literal("Owner's anvil name"));
        if(addressed){
            Leaves.addAddress(book,Component.literal("X 12 / Y -1 / Z -80"));
            CustomData.update(DataComponents.CUSTOM_DATA,book,t->t.putLong("kenomaPos",98765L));
        }
        return book;
    }
    private static void verifyNoChange(ItemStack item,String label){
        var untouched=item.copy();
        require(!Leaves.refreshIfOld(item),label+" unexpectedly migrated");
        require(ItemStack.matches(item,untouched),label+" mutated despite refusal");
    }
    public static void main(String[] args) throws Exception {
        SharedConstants.tryDetectVersion(); Bootstrap.bootStrap();
        var lookup=net.minecraft.data.registries.VanillaRegistries.createWorldLookup();
        net.minecraft.core.registries.BuiltInRegistries.DATA_COMPONENT_INITIALIZERS.build(lookup).forEach(p->p.apply());
        for(int prior:java.util.List.of(0,2)){
        var rows=new LinkedHashMap<String,String[]>();
        try(var r=new BufferedReader(new InputStreamReader(Objects.requireNonNull(BookEditionCheck.class.getResourceAsStream("/assets/terra_settlements/kenoma-original-"+(prior==0?"35":"36")+".tsv")),StandardCharsets.UTF_8))){
            r.lines().forEach(l->{var a=l.split("\t",-1);rows.put(a[0],Arrays.copyOfRange(a,1,a.length));});
        }
        int migrated=0,addressPages=0;
        for(var e:rows.entrySet()) {
            String id=e.getKey(); String[] row=e.getValue();
            for(int gen=0;gen<=2;gen++){
                boolean addressed=gen==2&&Pilgrimage.routes.containsKey(id);
                var old=original(id,row,addressed,gen);
                if(prior==2)CustomData.update(DataComponents.CUSTOM_DATA,old,t->t.putInt("kenomaTextEdition",2));
                var fresh=Leaves.make(id);
                var expected=fresh.get(DataComponents.WRITTEN_BOOK_CONTENT);
                var before=old.get(DataComponents.WRITTEN_BOOK_CONTENT);
                require(Leaves.refreshIfOld(old),id+" wasn't migrated");
                var now=old.get(DataComponents.WRITTEN_BOOK_CONTENT);
                require(now.generation()==gen&&now.author().equals(before.author())&&now.resolved()==before.resolved(),id+" copy metadata");
                require(now.pages().size()==expected.pages().size()+(addressed?1:0),id+" page count");
                require(now.pages().subList(0,expected.pages().size()).equals(expected.pages()),id+" page contents");
                require(now.title().equals(expected.title()),id+" wrong title");
                require(old.get(DataComponents.CUSTOM_NAME).getString().equals("Owner's anvil name"),id+" anvil name lost");
                var tag=old.get(DataComponents.CUSTOM_DATA).copyTag();
                require(tag.getStringOr("customMark","").equals("kept")&&tag.getStringOr("kenoma35","").equals(id),id+" identifying metadata lost");
                if(addressed){
                    require(now.pages().getLast().equals(before.pages().getLast())&&tag.getLongOr("kenomaPos",0)==98765L,id+" address changed"); addressPages++;
                }
                verifyNoChange(old,id+" double update"); verifyNoChange(fresh,id+" new edition");
                migrated++;
            }
        }
        var id="begin"; var row=rows.get(id);
        var unmarked=original(id,row,false,0);unmarked.remove(DataComponents.CUSTOM_DATA);verifyNoChange(unmarked,"unmarked player book");
        var edited=original(id,row,false,0);
        var b=edited.get(DataComponents.WRITTEN_BOOK_CONTENT);
        var pages=new ArrayList<>(b.pages());pages.set(0,Filterable.passThrough(Component.literal("My own text")));
        edited.set(DataComponents.WRITTEN_BOOK_CONTENT,b.withReplacedPages(pages));verifyNoChange(edited,"modified page");
        var augmented=original(id,row,false,0);Leaves.addAddress(augmented,Component.literal("personal note"));verifyNoChange(augmented,"extra pages");
        var newer=original(id,row,false,0);CustomData.update(DataComponents.CUSTOM_DATA,newer,t->t.putInt("kenomaTextEdition",22));verifyNoChange(newer,"future edition");
        verifyNoChange(new ItemStack(Items.BOOK),"plain book");
        System.out.printf("BOOK_EDITION_OK fromRevision="+prior+" books=%d originalAndCopies=%d addressed=%d%n",rows.size(),migrated,addressPages);
        }
    }
}
