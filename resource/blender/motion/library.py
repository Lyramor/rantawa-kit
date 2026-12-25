"""Daftar resmi clip dan urutan bangunnya. Nama di sini harus sama dengan kontrak."""
import clips
import clips_life  # noqa: F401  (mendaftarkan clip tambahan lewat dekorator)

ORDER = ("idle idle_tired idle_hips walk walk_tired walk_brisk run sit_down sit_idle stand_up talk_a talk_b talk_big listen "
         "wave point phone_look phone_call eat_sit laugh surprised facepalm scratch_head shrug sigh sweep carry_walk "
         "ride_motor squat_idle cook lean_wall "
         "typing lie_down lie_idle lie_side get_up sit_talk sit_listen sit_laugh sit_phone sit_floor drink_sit walk_phone "
         "carry_box wave_big bow_salim receive_salim pray_hands_greeting run_stop look_around clap dance_small cry_wipe "
         "baby_hold_idle baby_hold_walk "
         "sit_video_call umbrella_walk umbrella_idle").split()


def make_all(rig, only=None):
    m = clips.Maker(rig)
    for name in ORDER:
        if not only or name in only:
            yield clips.MAKERS[name](m)
