"""Testes do adaptador multi-locutor entre o jornal atual e a locução Gemini."""
from __future__ import annotations

import builtins
import os
import unittest
from unittest.mock import Mock, patch

import numpy as np

import integracao_radio as I


class RadioFake:
    VOZ = "pt-BR-AntonioNeural"
    VOZ2 = "pt-BR-FranciscaNeural"
    MANCHETE = {"rate": "+8%"}
    TOM = {"rate": "+3%"}

    def __init__(self):
        self.voz_original = Mock(name="voz_original")
        self.voz = self.voz_original
        self.chamadas_jornal = []
        self.resultado_edge = [("voz", "edge-audio")]
        self.falhar_captura = False
        self.roteiro_vazio = False
        self.partes_inconsistentes = False
        self.locutor_desconhecido = False
        self.texto_noticia = "Título regional."

    def falar_texto(self, texto):
        return texto.replace("Coromandel", "Koromandéu")

    def silencio(self, _seg):
        return np.zeros((1, 2), dtype=np.float32)

    def jornal(self, noticias, tmp, completo=True, troca=False, clima=""):
        self.chamadas_jornal.append((noticias, tmp, completo, troca, clima))
        if self.voz is self.voz_original:
            return self.resultado_edge
        if self.falhar_captura:
            raise RuntimeError("erro simulado na montagem")
        if self.roteiro_vazio:
            return []

        partes = []

        def falar(texto, locutor, tom):
            if self.locutor_desconhecido and not partes:
                locutor = "voz-nao-mapeada"
            self.voz(texto, tmp, locutor, tom)
            partes.append(("voz", None))

        falar("Abertura de Coromandel.", self.VOZ, self.MANCHETE)
        if clima:
            falar(clima, self.VOZ2, self.TOM)
        partes.append(("sting", None))
        falar(self.texto_noticia, self.VOZ, self.MANCHETE)
        partes.append(("pausa", 0.15))
        falar("Resumo da notícia.", self.VOZ2, self.TOM)
        partes.append(("sting", None))
        falar("Notícia regional.", self.VOZ2, self.MANCHETE)
        partes.append(("sting", None))
        falar("Encerramento.", self.VOZ, self.MANCHETE)
        if self.partes_inconsistentes:
            partes.pop()
        return partes

    def aparar(self, audio):
        return audio

    def nivel(self, audio, _nivel):
        return audio * 0.5


class IntegracaoRadioTests(unittest.TestCase):
    def setUp(self):
        self.radio = RadioFake()
        self.noticias = ["Notícia de Coromandel.", "Notícia regional."]
        self.client = object()

    def test_monta_roteiro_normalizado_e_restaura_voz(self):
        original = self.radio.voz
        roteiro = I.montar_roteiro(
            self.radio, self.noticias, clima="Tempo em Coromandel."
        )
        self.assertIn("Coromandéu", roteiro)
        self.assertNotIn("Koromandéu", roteiro)
        self.assertIn("Título regional.", roteiro)
        self.assertIs(self.radio.voz, original)

    def test_monta_partes_preserva_locutor_tom_stings_e_pausas(self):
        partes = I.montar_partes(
            self.radio, self.noticias, clima="Tempo em Coromandel."
        )
        tipos = [tipo for tipo, _ in partes]
        self.assertEqual(
            tipos,
            ["texto", "texto", "sting", "texto", "pausa", "texto",
             "sting", "texto", "sting", "texto"],
        )
        self.assertEqual(partes[2], ("sting", None))
        self.assertEqual(partes[4], ("pausa", 0.15))
        self.assertIn("Coromandéu", partes[0][1]["text"])
        self.assertEqual(partes[0][1]["speaker"], I.SPEAKER_PRIMARY)
        self.assertEqual(partes[1][1]["speaker"], I.SPEAKER_SECONDARY)
        self.assertEqual(partes[0][1]["style"], I.STYLE_MANCHETE)
        self.assertIs(self.radio.voz, self.radio.voz_original)

    def test_restaura_voz_mesmo_se_jornal_falhar(self):
        original = self.radio.voz
        self.radio.falhar_captura = True
        with self.assertRaisesRegex(RuntimeError, "montagem"):
            I.montar_partes(self.radio, self.noticias)
        self.assertIs(self.radio.voz, original)

    def test_agrupa_turnos_entre_stings_e_preserva_tags_de_pausa(self):
        partes = [
            ("texto", "Abertura."),
            ("texto", "Clima."),
            ("sting", None),
            ("texto", "Manchete."),
            ("pausa", 0.15),
            ("texto", "Resumo."),
            ("sting", None),
        ]
        blocos = I.agrupar_falas_por_sting(partes)
        self.assertEqual(
            [tipo for tipo, _ in blocos],
            ["dialogo", "sting", "dialogo", "sting"],
        )
        self.assertIn(I.PAUSA_CURTA, blocos[0][1][0]["text"])
        self.assertIn(I.PAUSA_CURTA, blocos[2][1][0]["text"])
        self.assertEqual(blocos[0][1][0]["speaker"], I.SPEAKER_PRIMARY)
        self.assertEqual(blocos[0][1][1]["speaker"], I.SPEAKER_PRIMARY)

    def test_segunda_voz_exige_configuracao_explicita_e_nao_consome_quota(self):
        sintetizar = Mock()
        criar_cliente = Mock(side_effect=AssertionError("cliente não deve ser criado"))

        with patch.dict(os.environ, {"RADIO_GEMINI_VOICE_2": ""}):
            with patch.object(I, "criar_cliente_gemini", criar_cliente):
                resultado = I.jornal_algenib_ou_edge(
                    self.radio, self.noticias, "/tmp",
                    sintetizar_dialogo=sintetizar,
                )

        self.assertEqual(resultado, self.radio.resultado_edge)
        self.assertEqual(I._mapa_de_vozes(), {I.SPEAKER_PRIMARY: "Algenib"})
        criar_cliente.assert_not_called()
        sintetizar.assert_not_called()

    @patch.dict(os.environ, {"RADIO_GEMINI_FREE_TIER_CONFIRMED": "1"})
    def test_usa_dialogo_algenib_e_voz_secundaria_preservando_stings(self):
        audios = [np.full((12, 2), i, dtype=np.float32) for i in range(1, 5)]
        sintetizar = Mock(side_effect=audios)
        registrar = Mock()
        original = self.radio.voz
        resultado = I.jornal_algenib_ou_edge(
            self.radio, self.noticias, "/tmp", clima="Tempo.",
            client=self.client, sintetizar_dialogo=sintetizar, registrar=registrar,
            voz_secundaria="Kore",
        )
        self.assertEqual(
            [tipo for tipo, _ in resultado],
            ["voz", "sting", "voz", "sting", "voz", "sting", "voz"],
        )
        self.assertEqual(sintetizar.call_count, 4)
        self.assertIs(self.radio.voz, original)
        self.assertEqual(len(self.radio.chamadas_jornal), 1)
        for chamada in sintetizar.call_args_list:
            self.assertIs(chamada.args[0], self.client)
            self.assertEqual(
                chamada.kwargs["speaker_voices"],
                {
                    I.SPEAKER_PRIMARY: "Algenib",
                    I.SPEAKER_SECONDARY: "Kore",
                },
            )
        self.assertEqual(
            [turno["speaker"] for turno in sintetizar.call_args_list[0].args[1]],
            [I.SPEAKER_PRIMARY, I.SPEAKER_SECONDARY],
        )
        segundo_bloco = sintetizar.call_args_list[1].args[1]
        self.assertEqual(
            [turno["speaker"] for turno in segundo_bloco],
            [I.SPEAKER_PRIMARY, I.SPEAKER_SECONDARY],
        )
        self.assertIn(I.PAUSA_CURTA, segundo_bloco[0]["text"])
        np.testing.assert_allclose(
            resultado[0][1], np.full((12, 2), 0.5, dtype=np.float32)
        )
        np.testing.assert_allclose(
            resultado[2][1], np.full((12, 2), 1.0, dtype=np.float32)
        )
        registrar.assert_not_called()

    @patch.dict(os.environ, {"RADIO_GEMINI_FREE_TIER_CONFIRMED": "1"})
    def test_voz_secundaria_pode_ser_sobrescrita_sem_alterar_algenib(self):
        sintetizar = Mock(side_effect=[
            np.ones((12, 2), dtype=np.float32) for _ in range(4)
        ])
        with patch.dict(os.environ, {"RADIO_GEMINI_VOICE_2": "Orus"}):
            I.jornal_algenib_ou_edge(
                self.radio, self.noticias, "/tmp", client=self.client,
                sintetizar_dialogo=sintetizar,
            )
        self.assertEqual(
            sintetizar.call_args_list[0].kwargs["speaker_voices"],
            {
                I.SPEAKER_PRIMARY: "Algenib",
                I.SPEAKER_SECONDARY: "Orus",
            },
        )

    def test_locutor_desconhecido_aciona_edge_antes_de_sintetizar(self):
        self.radio.locutor_desconhecido = True
        sintetizar = Mock()
        resultado = I.jornal_algenib_ou_edge(
            self.radio, self.noticias, "/tmp", client=self.client,
            sintetizar_dialogo=sintetizar,
        )
        self.assertEqual(resultado, self.radio.resultado_edge)
        sintetizar.assert_not_called()

    def test_voz_secundaria_igual_a_algenib_aciona_edge(self):
        sintetizar = Mock()
        resultado = I.jornal_algenib_ou_edge(
            self.radio, self.noticias, "/tmp", client=self.client,
            sintetizar_dialogo=sintetizar, voz_secundaria="Algenib",
        )
        self.assertEqual(resultado, self.radio.resultado_edge)
        sintetizar.assert_not_called()

    def test_limite_de_solicitacoes_aciona_edge_antes_de_sintetizar(self):
        sintetizar = Mock()
        criar_cliente = Mock(side_effect=AssertionError("não deveria criar cliente"))
        with patch.object(I, "criar_cliente_gemini", criar_cliente):
            resultado = I.jornal_algenib_ou_edge(
                self.radio, self.noticias, "/tmp", sintetizar_dialogo=sintetizar,
                max_solicitacoes=3,
            )
        self.assertEqual(resultado, self.radio.resultado_edge)
        criar_cliente.assert_not_called()
        sintetizar.assert_not_called()

    @patch.dict(os.environ, {"RADIO_GEMINI_FREE_TIER_CONFIRMED": "1"})
    def test_falha_em_bloco_intermediario_usa_jornal_edge_original(self):
        sintetizar = Mock(side_effect=[
            np.ones((12, 2), dtype=np.float32),
            RuntimeError("segredo-nao-deve-ir-ao-log"),
        ])
        registrar = Mock()
        resultado = I.jornal_algenib_ou_edge(
            self.radio, self.noticias, "/tmp", client=self.client,
            sintetizar_dialogo=sintetizar, registrar=registrar,
            voz_secundaria="Kore",
        )
        self.assertEqual(resultado, self.radio.resultado_edge)
        self.assertEqual(sintetizar.call_count, 2)
        self.assertEqual(len(self.radio.chamadas_jornal), 2)
        self.assertEqual(
            registrar.call_args.args[0],
            "Algenib indisponível (RuntimeError); usando Edge TTS.",
        )
        self.assertNotIn("segredo", registrar.call_args.args[0])

    def test_chave_sem_confirmacao_free_tier_aciona_edge_sem_importar_sdk(self):
        sintetizar = Mock()
        real_import = builtins.__import__

        def guarded_import(name, *args, **kwargs):
            if name == "google":
                raise AssertionError("O SDK não deveria ser importado sem confirmação do Free Tier.")
            return real_import(name, *args, **kwargs)

        with patch.dict(os.environ, {"GEMINI_API_KEY": "placeholder"}, clear=True):
            with patch("builtins.__import__", side_effect=guarded_import):
                resultado = I.jornal_algenib_ou_edge(
                    self.radio, self.noticias, "/tmp",
                    sintetizar_dialogo=sintetizar, voz_secundaria="Kore",
                )

        self.assertEqual(resultado, self.radio.resultado_edge)
        sintetizar.assert_not_called()

    @patch.dict(os.environ, {"RADIO_GEMINI_FREE_TIER_CONFIRMED": "1"})
    def test_cliente_injetado_nao_bypassa_confirmacao_free_tier(self):
        sintetizar = Mock()
        with patch.dict(os.environ, {}, clear=True):
            resultado = I.jornal_algenib_ou_edge(
                self.radio, self.noticias, "/tmp", client=self.client,
                sintetizar_dialogo=sintetizar, voz_secundaria="Kore",
            )
        self.assertEqual(resultado, self.radio.resultado_edge)
        sintetizar.assert_not_called()

    def test_chave_ausente_aciona_edge_sem_sintese(self):
        sintetizar = Mock()
        with patch.object(
            I, "criar_cliente_gemini",
            side_effect=RuntimeError("GEMINI_API_KEY não configurada"),
        ):
            resultado = I.jornal_algenib_ou_edge(
                self.radio, self.noticias, "/tmp", sintetizar_dialogo=sintetizar,
                voz_secundaria="Kore",
            )
        self.assertEqual(resultado, self.radio.resultado_edge)
        sintetizar.assert_not_called()

    @patch.dict(os.environ, {"RADIO_GEMINI_FREE_TIER_CONFIRMED": "1"})
    def test_sem_fallback_propaga_erro_sem_chamar_edge(self):
        sintetizar = Mock(side_effect=RuntimeError("falha TTS"))
        with self.assertRaisesRegex(RuntimeError, "falha TTS"):
            I.jornal_algenib_ou_edge(
                self.radio, self.noticias, "/tmp", client=self.client,
                fallback_edge=False, sintetizar_dialogo=sintetizar, voz_secundaria="Kore",
            )
        self.assertEqual(len(self.radio.chamadas_jornal), 1)

    def test_roteiro_vazio_cai_no_fallback(self):
        self.radio.roteiro_vazio = True
        resultado = I.jornal_algenib_ou_edge(
            self.radio, self.noticias, "/tmp", client=self.client
        )
        self.assertEqual(resultado, self.radio.resultado_edge)

    def test_texto_longo_cai_no_fallback_antes_de_sintetizar(self):
        self.radio.texto_noticia = "x" * 8100
        sintetizar = Mock()
        resultado = I.jornal_algenib_ou_edge(
            self.radio, self.noticias, "/tmp", client=self.client,
            sintetizar_dialogo=sintetizar,
        )
        self.assertEqual(resultado, self.radio.resultado_edge)
        sintetizar.assert_not_called()

    def test_partes_inconsistentes_acionam_fallback(self):
        self.radio.partes_inconsistentes = True
        sintetizar = Mock()
        resultado = I.jornal_algenib_ou_edge(
            self.radio, self.noticias, "/tmp", client=self.client,
            sintetizar_dialogo=sintetizar,
        )
        self.assertEqual(resultado, self.radio.resultado_edge)
        sintetizar.assert_not_called()

    def test_limite_invalido_e_rejeitado(self):
        with self.assertRaises(ValueError):
            I.jornal_algenib_ou_edge(
                self.radio, self.noticias, "/tmp", max_solicitacoes=True
            )


if __name__ == "__main__":
    unittest.main()
