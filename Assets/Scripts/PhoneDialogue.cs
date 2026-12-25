using TMPro;
using UnityEngine;
using UnityEngine.InputSystem;
using System;

public class PhoneDialogue : MonoBehaviour
{
    [SerializeField] private CameraLooker _looker;
    [SerializeField] private PlayerMover _playerMover;
    [SerializeField] private LightController _lightController;
    [SerializeField] private DialigueNode _startNode;
    [SerializeField] private DialigueNode[] _nodes;
    [SerializeField] private TextMeshProUGUI _nameText;
    [SerializeField] private TextMeshProUGUI _speakerText;
    [SerializeField] private GameObject _dialoguePanel;
    [SerializeField] private AudioSource _audioSource;
    [SerializeField] private AudioClip _phoneClip;

    public event Action StartQuest;

    private int _nodeCount = 0;

    private void Start()
    {
        PlayCall(true);
    }


    private void OnTriggerEnter(Collider other)
    {
        if (other.CompareTag("Player"))
        {
            PlayCall(false);
            StartDialogue();
        }
    }

    private void StartDialogue()
    {
        _dialoguePanel.SetActive(true);

        Cursor.lockState = CursorLockMode.None;
        Cursor.visible = true;
        _looker.enabled = false;

        _playerMover.enabled = false;
        _lightController.enabled = false;

        ShowNode(_startNode);
    }

    private void ShowNode(DialigueNode node)
    {
        _nameText.text = node.SpeakerName;
        _speakerText.text = node.SpeakerText;

        _audioSource.PlayOneShot(node.VoiceClip);
    }

    public void OnContinueButton()
    {
        if (_nodeCount >= _nodes.Length)
        {
            EndDialogue();

            StartQuest?.Invoke();

            return;
        }

        ShowNode(_nodes[_nodeCount]);
        _nodeCount++;
    }

    private void EndDialogue()
    {
        _dialoguePanel.SetActive(false);
        _nodeCount = 0;

        Cursor.lockState = CursorLockMode.Locked;
        Cursor.visible = false;
        _looker.enabled = true;
        _playerMover.enabled = true;
        _lightController.enabled = true;
    }

    public void PlayCall(bool isPlaying)
    {
        if (isPlaying)
        {
            _audioSource.loop = true;
            _audioSource.clip = _phoneClip;
            _audioSource.Play();
        }
        else
        {
            _audioSource.loop = false;
            _audioSource.Stop();
        }
    }
}
