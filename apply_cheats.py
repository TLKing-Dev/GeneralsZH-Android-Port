#!/usr/bin/env python3
# Adds our extra cheats to the source just before the build. Stops if the source has changed.
def edit(path, old, new):
    text = open(path, encoding="utf-8").read()
    if text.count(old) != 1:
        raise SystemExit(f"Cannot patch {path}: expected one match for {old!r}")
    open(path, "w", encoding="utf-8").write(text.replace(old, new))

GAME = "GeneralsMD/Code/GameEngine/"
MENU = GAME + "Source/GameClient/GUI/GUICallbacks/Menus/CheatMenu.cpp"
PLAYER = GAME + "Include/Common/Player.h"
BODY = GAME + "Source/GameLogic/Object/Body/ActiveBody.cpp"

# The new cheat's number
edit("Core/GameEngine/Include/GameLogic/GXSinglePlayerCheat.h", "\tCOUNT\n",
     "\tTOGGLE_GOD_MODE,\n\tCOUNT\n")

# Remember on/off for each player, off at the start of a game
edit(PLAYER, "\tvoid toggleInstantBuild()",
     "\tBool m_gxGodMode = FALSE;\n\tvoid toggleInstantBuild()")
edit(GAME + "Source/Common/RTS/Player.cpp", "\tm_DEMO_instantBuild = FALSE;\n",
     "\tm_DEMO_instantBuild = FALSE;\n\tm_gxGodMode = FALSE;\n")

edit("Core/GameEngine/Source/GameLogic/System/GameLogicDispatch.cpp",
     "\t\t\t\tcase GXSinglePlayerCheat::REVEAL_MAP:\n",
     "\t\t\t\tcase GXSinglePlayerCheat::TOGGLE_GOD_MODE:\n"
     "\t\t\t\t\tmsgPlayer->m_gxGodMode = !msgPlayer->m_gxGodMode;\n"
     "\t\t\t\t\tbreak;\n"
     "\t\t\t\tcase GXSinglePlayerCheat::REVEAL_MAP:\n")

# Ignore damage to your own units and buildings (selling and scripted removal still work)
edit(BODY, "\tif( obj->isEffectivelyDead() )\n\t\treturn;\n\n\tObject *damager",
     "\tif( obj->isEffectivelyDead() )\n\t\treturn;\n\n"
     "\tPlayer *gxOwner = obj->getControllingPlayer();\n"
     "\tif( gxOwner && gxOwner->m_gxGodMode && damageInfo->in.m_damageType != DAMAGE_HEALING\n"
     "\t\t\t&& damageInfo->in.m_damageType != DAMAGE_UNRESISTABLE )\n\t\treturn;\n\n"
     "\tObject *damager")

# The button, showing ON or OFF
edit(MENU, "\tBool instantBuildShown()",
     "\tInt s_godToggles = 0;\n\tUnsignedInt s_godFrame = 0;\n\n"
     "\tvoid setGodLabel()\n\t{\n"
     "\t\tPlayer *player = ThePlayerList ? ThePlayerList->getLocalPlayer() : nullptr;\n"
     "\t\tBool on = player && player->m_gxGodMode;\n"
     "\t\tif (TheGameLogic && TheGameLogic->getFrame() == s_godFrame && (s_godToggles & 1))\n"
     "\t\t\ton = !on;\n"
     "\t\tif (GameWindow *button = s_buttons[GXSinglePlayerCheat::TOGGLE_GOD_MODE])\n"
     '\t\t\tGadgetButtonSetText(button, UnicodeString(on ? L"God mode: ON" : L"God mode: OFF"));\n'
     "\t}\n\n\tBool instantBuildShown()")
edit(MENU, "\t\tconst wchar_t *said = cheat ==",
     "\t\tif (cheat == GXSinglePlayerCheat::TOGGLE_GOD_MODE)\n\t\t{\n"
     "\t\t\tif (TheGameLogic->getFrame() != s_godFrame)\n\t\t\t{\n"
     "\t\t\t\ts_godFrame = TheGameLogic->getFrame();\n\t\t\t\ts_godToggles = 0;\n\t\t\t}\n"
     "\t\t\t++s_godToggles;\n\t\t\tsetGodLabel();\n\t\t\treturn;\n\t\t}\n"
     "\t\tconst wchar_t *said = cheat ==")
edit(MENU, "\tsetInstantLabel();\n\n\ts_hiddenOptions", "\tsetInstantLabel();\n\tsetGodLabel();\n\n\ts_hiddenOptions")
print("Cheats applied")
