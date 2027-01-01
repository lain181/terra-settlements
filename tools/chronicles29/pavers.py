"""Compile one isolated method against a minimal copy of the exact 26.3 API.
package.py additionally checks every dependency against the 0.28 Builder class.
Only TrailPaving.class is exported.
"""
from pathlib import Path
import tempfile,subprocess
def build():
    with tempfile.TemporaryDirectory() as d:
        folder=Path(d)
        files={
        'BlockState':'package net.minecraft.world.level.block.state; public class BlockState{}',
        'Block':'package net.minecraft.world.level.block; import net.minecraft.world.level.block.state.BlockState; public class Block{ public BlockState defaultBlockState(){return null;}}',
        'Blocks':'package net.minecraft.world.level.block; public class Blocks{public static ColorCollection<Block> DYED_TERRACOTTA;}',
        'ColorCollection':'package net.minecraft.world.level.block; public class ColorCollection<T>{public T blue(){return null;} public T green(){return null;} public T red(){return null;}}',
        'Palette':'package dev.terrasettlements; enum Palette{VALLEY}',
        'StreetWorks':'package dev.terrasettlements; import net.minecraft.world.level.block.state.BlockState; final class StreetWorks{static BlockState surface(int kind,int stair,Palette p,long seed,int x,int z){return null;}}'}
        for name,value in files.items():(folder/(name+'.java')).write_text(value)
        subprocess.run(['java','-m','jdk.compiler/com.sun.tools.javac.Main','-d',d,*folder.glob('*.java'),
                        'src/main/java/dev/terrasettlements/TrailPaving.java'],check=True)
        return (folder/'dev/terrasettlements/TrailPaving.class').read_bytes()
