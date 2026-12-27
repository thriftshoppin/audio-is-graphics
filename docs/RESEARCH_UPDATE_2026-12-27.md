# Research update, 2026-12-27: a road you can read, and drums that come out by subtraction

Originator: Lehman (Mac) McLemore. AI-assisted research with Willow, Claude and Rigel. All rights reserved; see LICENSE.

No audio is included. The pictures are drawn from audio.

## The board
Mac wanted to look at sound the way he reads a spectrogram: as terrain he moves over, not a sheet. The board draws whatever is playing as a road. Time runs down the road, height is loudness, and each half of the road is one ear, with a line down the middle.

![The board running live, bass at the outer edges](../figures/board/board_live_bass_at_the_edges.jpg)

*Live, with the bass at the outer edges and the sides as you would see them facing a stage.*

It has already earned its place. On a track where a map of numbers put the first kick at 4:19, the picture showed a hit crossing the middle on every beat well before that. Checked against the numbers, the beat starts at about 3:55.

![Hits crossing the middle of the road on every beat](../figures/board/strobe_hits_across_the_middle.jpg)

## Taking a track apart and putting it back
Test track: Strobe by deadmau5, from a lossy copy. The idea is Mac's: tap the tempo, compare each attack to the next one, and treat a repeating patch as something you can play out and take off.

- The tempo is exactly 128. From 4:00 to 9:50 the hits land on the same sample of the beat.
- Below 400 Hz the kick is a 94 to 98% exact copy from hit to hit. So the drums can be averaged, sharpened and subtracted, instead of guessed at with a mask.
- The music under a clap is read from the beats that have no clap.
- Six stems came out: kick, clap, hats, low end, synths, and air with the sweeps. Read back from the finished files, they add up to the original with none of 61,140,184 samples different. Leaving one stem out fails the same check.

![Original, kick, clap, hats and the rest, 7:00 to 7:08](../figures/strobe/drums_lifted_out.jpg)

*Top to bottom: original, kick, clap, hats, everything else. Orange is the middle, blue is the sides.*

Adding back proves the conversion is clean. It does not prove each stem holds the right sound. For that there is a made-up track with a true answer in `experiments/exact_repeats/`. The music went from 7.7 dB under the drums to 7.0 dB over them. The mark was 10, so it missed. The kick passed at 16.6.

## What failed
- **Grouping pieces into instruments.** On made-up pairs of instruments, every method put 50 to 54% of the sound in the right one, where chance is 50 and the mark was 90. The groups were pitch zones again.
- **Following each line as it bends.** The pieces came out worse than plain grid blocks, even with the answer key doing the grouping. On that track, 45% of one synth's sound sat on lines another part also played. A line is not owned by one player, so a piece needs two owners and a share for each.
- **Asking whether known players can explain a passage.** With free pitch and a free filter they can explain anything. It found one instrument in a ten-minute track.
- **Splitting moving notes from held ones.** It cut single notes in half, so the synths are still one stem.

## What helped
Comparing the two ears was the only clue that improved grouping on real sound: 56 to 67%, and back to 52% when that clue was shuffled. One pair of parts, so it is a lead and not a result.

## Not verified
The low end is a pitch cut near 86 Hz, not an instrument. The exact-repeat method needs a fixed tempo and programmed drums, and has not been tried on a live drummer. One real track. No independent replication.

## Next
A change detector that runs with the board. It expects what played last time, and what it gets wrong is the signal. Forward, a miss marks where something starts. Backward, it marks where something ends. Where both miss, something really changed. This is a plan. It is not built.
