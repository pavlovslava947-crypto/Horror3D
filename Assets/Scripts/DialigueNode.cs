using UnityEngine;

[CreateAssetMenu(fileName = "DialigueNode", menuName = "Scriptable Objects/DialigueNode")]
public class DialigueNode : ScriptableObject
{
    [SerializeField] private string _speakerName;

    [TextArea(3, 5)]
    [SerializeField] private string _speakerText;
    [SerializeField] private AudioClip _voiceClip;

    public string SpeakerName => _speakerName;
    public string SpeakerText => _speakerText;
    public AudioClip VoiceClip => _voiceClip;
}
