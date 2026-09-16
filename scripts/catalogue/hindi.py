"""Hindi catalogue - assembled from the four themed parts."""
from . import hindi_part1, hindi_part2, hindi_part3, hindi_part4

SONGS = (hindi_part1.SONGS + hindi_part2.SONGS
         + hindi_part3.SONGS + hindi_part4.SONGS)
